"""Codex MCP: bounded, explicit tabular reshaping with pandas."""
import argparse
import json
import pandas as pd
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from tabular import read_dataset, require_columns, number, empty, export_frame, MAX_ROWS

server=FastMCP('dataframe-workbench',log_level='ERROR')
WRITE=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False)

def frame(path,sheet,encoding,delimiter):
    headers,rows,warnings=read_dataset(path,sheet,encoding,delimiter)
    return pd.DataFrame(rows,columns=headers),warnings

@server.tool(annotations=WRITE)
def melt_local_table(path:str,output:str,id_columns:list[str],value_columns:list[str],
                     variable_name:str='字段',value_name:str='数值',sheet:str|None=None,
                     encoding:str='utf-8-sig',delimiter:str=',')->dict:
    """Convert a wide XLSX/CSV to a NEW long XLSX. Preserve identifier strings. Max 50000 output rows.

    List disjoint id_columns and value_columns explicitly. No source modification or implicit numeric conversion.
    """
    df,warnings=frame(path,sheet,encoding,delimiter)
    require_columns(list(df),id_columns+value_columns)
    if not value_columns or len(set(id_columns+value_columns))!=len(id_columns+value_columns):
        raise ValueError('Provide unique, disjoint ID and value columns.')
    if not variable_name or not value_name or variable_name==value_name or variable_name in df or value_name in df:
        raise ValueError('Output field names must be distinct and not collide with input columns.')
    if len(df)*len(value_columns)>MAX_ROWS:raise ValueError('Long table would exceed 50000 rows.')
    result=export_frame(df.melt(id_vars=id_columns,value_vars=value_columns,var_name=variable_name,value_name=value_name),output)
    result.update(input_rows=len(df),warnings=warnings);return result

@server.tool(annotations=WRITE)
def pivot_local_table(path:str,output:str,index:list[str],column:str,value:str,
                      aggregation:str='sum',sheet:str|None=None,
                      encoding:str='utf-8-sig',delimiter:str=',')->dict:
    """Write a NEW pivot XLSX. aggregation=sum|mean|count. No implicit filling of missing values with zero.

    Sum/mean explicitly interpret the value field as numeric; invalid text and leading-zero IDs are rejected.
    count counts nonmissing values. Missing grouping keys are rejected; max 5000 groups/128 output columns.
    """
    df,warnings=frame(path,sheet,encoding,delimiter)
    require_columns(list(df),index+[column,value])
    if not index or len(set(index+[column,value]))!=len(index)+2 or aggregation not in {'sum','mean','count'}:
        raise ValueError('Use distinct index, column and value fields and sum/mean/count.')
    for key in index+[column]:
        if any(empty(v) for v in df[key]):raise ValueError('Grouping keys contain missing values.')
    if aggregation!='count':
        values=[]
        for v in df[value]:
            n=number(v)
            if n is None and not empty(v):raise ValueError('Value field contains nonnumeric text/leading-zero IDs; clean or select another field.')
            values.append(n)
        df[value]=pd.Series(values,dtype='float64')
    else:df[value]=df[value].map(lambda v:None if empty(v) else v)
    if df[column].nunique()+len(index)>128:raise ValueError('Pivot would exceed 128 output columns.')
    group=df.groupby(index+[column],sort=False,observed=True,dropna=False)[value]
    if group.ngroups>5000:raise ValueError('More than 5000 observed groups.')
    result=group.sum(min_count=1) if aggregation=='sum' else group.mean() if aggregation=='mean' else group.count()
    wide=result.unstack(column).reset_index()
    wide.columns=[str(c) for c in wide.columns]
    exported=export_frame(wide,output);exported.update(aggregation=aggregation,input_rows=len(df),warnings=warnings);return exported

@server.tool(annotations=WRITE)
def join_local_tables(left_path:str,right_path:str,output:str,keys:list[str],how:str='left',
                      relationship:str='many_to_one',left_sheet:str|None=None,right_sheet:str|None=None,
                      encoding:str='utf-8-sig',delimiter:str=',')->dict:
    """Join two local tables into a NEW XLSX. Validate one_to_one|many_to_one|one_to_many keys before joining.

    how=left|inner|outer. Missing keys and many-to-many Cartesian joins are rejected. Text IDs stay text;
    exact values/types determine matching; numeric XLSX keys and CSV text keys are not implicitly harmonized.
    """
    if not keys or len(set(keys))!=len(keys) or how not in {'left','inner','outer'} or relationship not in {'one_to_one','many_to_one','one_to_many'}:
        raise ValueError('Check keys, how, and relationship. Many-to-many is not supported.')
    left,lw=frame(left_path,left_sheet,encoding,delimiter);right,rw=frame(right_path,right_sheet,encoding,delimiter)
    require_columns(list(left),keys);require_columns(list(right),keys)
    for df in (left,right):
        if any(empty(v) for key in keys for v in df[key]):raise ValueError('Join keys contain missing values.')
    if relationship in {'one_to_one','one_to_many'} and left.duplicated(keys).any():raise ValueError('Left keys must be unique.')
    if relationship in {'one_to_one','many_to_one'} and right.duplicated(keys).any():raise ValueError('Right keys must be unique.')
    # Encode original type/value, avoiding implicit conversion of strings and numbers during pandas merge.
    def typed(v):return json.dumps([type(v).__name__,v],ensure_ascii=False,default=str)
    temp='__codex_join_key__'
    if temp in left or temp in right:raise ValueError('Reserved temporary column name in input.')
    left[temp]=[json.dumps([typed(v) for v in row],ensure_ascii=False) for row in left[keys].itertuples(index=False,name=None)]
    right[temp]=[json.dumps([typed(v) for v in row],ensure_ascii=False) for row in right[keys].itertuples(index=False,name=None)]
    # Keep left keys and fill unmatched outer keys from the right explicitly.
    rename={key:temp+str(i) for i,key in enumerate(keys)}
    if any(c in left or c in right for c in rename.values()):raise ValueError('Reserved column name in input.')
    merged=left.merge(right.rename(columns=rename),on=temp,how=how,validate=relationship,suffixes=('','_right'),sort=False)
    for key in keys:merged[key]=merged[key].where(merged[key].notna(),merged[rename[key]])
    merged=merged.drop(columns=[temp,*rename.values()])
    result=export_frame(merged,output);result.update(left_rows=len(left),right_rows=len(right),relationship=relationship,warnings=lw+rw);return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');parser.add_argument('--stdio',action='store_true');args=parser.parse_args()
    if args.check:print(json.dumps({'ok':True,'plugin':'dataframe-workbench','pandas':pd.__version__}))
    else:server.run(transport='stdio')

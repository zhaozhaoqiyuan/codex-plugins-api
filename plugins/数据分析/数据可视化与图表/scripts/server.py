"""Matplotlib Agg export with local inputs and bounded point counts."""
import argparse
import io
import json
import os
import warnings
from pathlib import Path
os.environ.setdefault('MPLCONFIGDIR',str(Path(os.environ.get('CODEX_API_PLUGIN_CACHE',Path(os.environ.get('LOCALAPPDATA',Path.home()))/'CodexApiPlugins'))/'cache/matplotlib'))
import matplotlib
matplotlib.use('Agg')
from matplotlib import pyplot as plt, font_manager
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from tabular import read_dataset, require_columns, number, empty
from file_utils import new_path,save_new

server=FastMCP('data-visualization',log_level='ERROR')
WRITE=ToolAnnotations(readOnlyHint=False,destructiveHint=False,openWorldHint=False)

@server.tool(annotations=WRITE)
def export_data_chart(path:str,output:str,kind:str,x_column:str,y_column:str|None=None,
                       title:str='',aggregation:str|None=None,bins:int=20,sheet:str|None=None,
                       encoding:str='utf-8-sig',delimiter:str=',')->dict:
    """Export a NEW PNG or self-contained SVG: bar|line|scatter|histogram, from local XLSX/CSV.

    Histogram uses numeric x; scatter uses complete numeric x/y; line preserves input order (sort source first
    for dates). bar/line may aggregate sum|mean|count by exact text x values. No hidden top-N truncation:
    bar<=100 categories, line/scatter<=2000 points. Missing/nonnumeric values excluded with counts.
    """
    if kind not in {'bar','line','scatter','histogram'} or aggregation not in {None,'sum','mean','count'}:
        raise ValueError('Check kind and optional sum/mean/count aggregation.')
    if not 1<=bins<=100 or len(title)>200:raise ValueError('bins=1..100; title at most 200 characters.')
    if kind in {'scatter','histogram'} and aggregation:raise ValueError('Aggregation only supported for bar/line.')
    suffix=Path(output).suffix.lower()
    if suffix not in {'.png','.svg'}:raise ValueError('Output must end in .png or .svg.')
    target=new_path(output,suffix)
    headers,rows,notes=read_dataset(path,sheet,encoding,delimiter)
    require_columns(headers,[x_column]+([y_column] if y_column else []))
    if kind!='histogram' and not y_column and aggregation!='count':raise ValueError('Provide y_column, except count aggregation.')
    groups={};points=[]
    for row in rows:
        xv=row[x_column];yn=number(row[y_column]) if y_column else None
        if kind=='histogram':
            if (xn:=number(xv)) is not None:points.append(xn)
        elif kind=='scatter':
            if (xn:=number(xv)) is not None and yn is not None:points.append((xn,yn))
        elif not empty(xv) and (aggregation=='count' or yn is not None):
            key=str(xv)
            if aggregation:groups.setdefault(key,[]).append(1 if aggregation=='count' else yn)
            else:points.append((key,yn))
    used=len(points) if not aggregation else sum(map(len,groups.values()))
    if aggregation:
        import math
        points=[(k,len(v) if aggregation=='count' else math.fsum(v) if aggregation=='sum' else math.fsum(v)/len(v)) for k,v in groups.items()]
    if not points:raise ValueError('No usable data for this chart.')
    if kind!='histogram' and len(points)>(100 if kind=='bar' else 2000):raise ValueError('Too many points/categories; filter or aggregate explicitly first.')
    available={f.name for f in font_manager.fontManager.ttflist}
    font=next((f for f in ['Microsoft YaHei','SimHei','Noto Sans CJK SC','WenQuanYi Micro Hei'] if f in available),'DejaVu Sans')
    with plt.rc_context({'font.family':font,'axes.unicode_minus':False,'svg.fonttype':'path'}):
        fig,ax=plt.subplots(figsize=(10,6),layout='constrained')
        try:
            if kind=='histogram':ax.hist(points,bins=bins,color='#245A81',edgecolor='white');ax.set_ylabel('Count')
            else:
                xs,ys=zip(*points)
                if kind=='scatter':ax.scatter(xs,ys,s=18,alpha=.7)
                else:
                    if kind=='bar':ax.bar(range(len(xs)),ys,color='#245A81')
                    else:ax.plot(range(len(xs)),ys,color='#245A81')
                    stride=max(1,(len(xs)+19)//20)
                    ax.set_xticks(list(range(0,len(xs),stride)),[str(xs[i]) for i in range(0,len(xs),stride)],rotation=45,ha='right')
                ax.set_ylabel(y_column or 'Count')
            ax.set_xlabel(x_column);ax.set_title(title);ax.grid(axis='y',alpha=.2)
            with warnings.catch_warnings(record=True) as caught:
                warnings.simplefilter('always');buf=io.BytesIO();fig.savefig(buf,format=suffix[1:],dpi=160)
            result=save_new(target,buf.getvalue())
        finally:plt.close(fig)
    result.update(kind=kind,input_rows=len(rows),used_rows=used,excluded_rows=len(rows)-used,plotted_items=len(points),font=font,
                  warnings=notes+list(dict.fromkeys(str(w.message) for w in caught)))
    return result

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true');parser.add_argument('--stdio',action='store_true');args=parser.parse_args()
    if args.check:print(json.dumps({'ok':True,'plugin':'data-visualization','backend':matplotlib.get_backend(),'matplotlib':matplotlib.__version__}))
    else:server.run(transport='stdio')

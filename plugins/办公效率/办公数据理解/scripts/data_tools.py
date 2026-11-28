"""Deterministic analysis of local XLSX/CSV data. No remote service or code evaluation."""
import argparse
import csv
import json
import math
import re
import statistics
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime
from typing import Any
from openpyxl import Workbook, load_workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Font, PatternFill
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from file_utils import input_path, new_path, save_office

server = FastMCP("office-data-insights", log_level="ERROR")
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
MAX_ROWS, MAX_COLUMNS = 50000, 128

def scalar(value):
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    return value

def empty(value):
    return value is None or isinstance(value, str) and not value.strip()

def number(value):
    if isinstance(value, bool) or empty(value):
        return None
    if isinstance(value, (int, float)):
        result = float(value)
    elif isinstance(value, str):
        text = value.strip()
        if re.fullmatch(r"[+-]?0\d+", text):
            return None  # Preserve identifier strings such as 00123.
        if not re.fullmatch(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", text):
            return None
        result = float(text)
    else:
        return None
    return result if math.isfinite(result) else None

def read_dataset(path, sheet=None, encoding="utf-8-sig", delimiter=","):
    source = input_path(path, {".csv", ".xlsx"})
    warnings = []
    if source.suffix.lower() == ".csv":
        if encoding not in {"utf-8-sig", "utf-8", "gb18030"} or delimiter not in {",", ";", "\t", "|"}:
            raise ValueError("CSV encoding: utf-8-sig/utf-8/gb18030; delimiter: comma/semicolon/tab/pipe.")
        with source.open(encoding=encoding, newline="") as f:
            reader = csv.reader(f, delimiter=delimiter)
            rows = []
            for row in reader:
                if len(rows) > MAX_ROWS or len(row) > MAX_COLUMNS:
                    raise ValueError("Dataset exceeds 50000 data rows / 128 columns.")
                rows.append(row)
    else:
        with zipfile.ZipFile(source) as archive:
            if sum(x.file_size for x in archive.infolist()) > 100*1024*1024:
                raise ValueError("Expanded XLSX exceeds 100 MiB.")
        book = load_workbook(source, read_only=True, data_only=False)
        try:
            ws = book[sheet] if sheet else book.active
            if ws.max_row > MAX_ROWS+1 or ws.max_column > MAX_COLUMNS:
                raise ValueError("Dataset exceeds 50000 data rows / 128 columns.")
            formulas = sum(isinstance(v, str) and v.startswith("=") for row in ws.iter_rows(values_only=True) for v in row)
            sheet_name = ws.title
        finally:
            book.close()
        book = load_workbook(source, read_only=True, data_only=True)
        try:
            rows = [[scalar(v) for v in row] for row in book[sheet_name].iter_rows(values_only=True)]
        finally:
            book.close()
        if formulas:
            warnings.append(f"{formulas} formula cells: analysis uses cached values, never recalculates formulas; absent caches are counted as missing.")
    if not rows:
        raise ValueError("Dataset is empty.")
    headers = [str(v).strip() if v is not None else "" for v in rows[0]]
    while headers and not headers[-1] and all(len(row)<len(headers) or empty(row[len(headers)-1]) for row in rows[1:]):
        headers.pop()
    if not headers or any(not h for h in headers) or len(set(headers)) != len(headers):
        raise ValueError("The first row must contain unique, nonempty column names.")
    width = len(headers)
    if any(len(row)>width and any(not empty(x) for x in row[width:]) for row in rows[1:]):
        raise ValueError("A data row has values beyond the header columns.")
    data = [dict(zip(headers, (row+[None]*width)[:width])) for row in rows[1:]]
    return headers, data, warnings

def require_columns(headers, selected):
    missing = [c for c in selected if c not in headers]
    if missing:
        raise ValueError("Unknown columns: "+", ".join(missing))

def summary(values):
    numbers = [n for value in values if (n:=number(value)) is not None]
    result = {"numeric_count": len(numbers), "missing": sum(empty(x) for x in values),
              "non_numeric": sum(not empty(x) and number(x) is None for x in values)}
    if numbers:
        result.update(sum=math.fsum(numbers), mean=statistics.mean(numbers), median=statistics.median(numbers),
                      min=min(numbers), max=max(numbers), population_stddev=statistics.pstdev(numbers))
    if len(numbers)>=4:
        qs = statistics.quantiles(numbers, n=4, method="inclusive")
        result.update(q1=qs[0], q3=qs[2], iqr=qs[2]-qs[0])
    return result

def workbook_for(headers, rows, title="数据"):
    book = Workbook(); ws = book.active; ws.title = title
    ws.append(headers)
    for row in rows:
        ws.append([scalar(row.get(h)) for h in headers])
    # Preserve text imported from files literally; do not create formulas from CSV content.
    for row in ws:
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = "s"
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF"); c.fill = PatternFill("solid", fgColor="245A81")
    ws.freeze_panes = "A2"; ws.auto_filter.ref = ws.dimensions
    return book

@server.tool(annotations=READ)
def profile_office_data(path: str, sheet: str | None = None, encoding: str = "utf-8-sig", delimiter: str = ",") -> dict:
    """Understand XLSX/CSV: shape, missing/duplicate counts, numeric statistics, top categories and IQR outliers.

    First row is the header; max 50000 rows/128 columns. Numeric strings with leading zeros stay text.
    IQR outliers are review candidates, not proof of errors or causes. No formula recalculation.
    """
    headers, rows, warnings = read_dataset(path, sheet, encoding, delimiter)
    fields = []
    for name in headers:
        values = [r[name] for r in rows]
        stat = summary(values)
        counts = Counter(str(x) for x in values if not empty(x))
        outliers = []
        if stat.get("iqr", 0) > 0:
            low, high = stat["q1"]-1.5*stat["iqr"], stat["q3"]+1.5*stat["iqr"]
            candidates = [{"row":i+2,"value":v} for i,v in enumerate(values) if (n:=number(v)) is not None and (n<low or n>high)]
            outliers = candidates[:20]
            stat["outlier_count"] = len(candidates)
        fields.append({"name":name, **stat, "unique":len(counts), "top_values":counts.most_common(10), "outliers":outliers})
    duplicates = len(rows)-len({json.dumps(r,sort_keys=True,ensure_ascii=False,default=str) for r in rows})
    return {"rows":len(rows), "columns":len(headers), "fields":fields, "duplicate_rows":duplicates,
            "sample":rows[:10], "warnings":warnings}

@server.tool(annotations=WRITE)
def clean_office_data(path: str, output: str, sheet: str | None = None,
                       deduplicate_by: list[str] | None = None, trim_text: bool = True,
                       drop_empty_rows: bool = True, convert_numeric_text: bool = False,
                       encoding: str = "utf-8-sig", delimiter: str = ",") -> dict:
    """Clean a NEW XLSX copy: trim whitespace, remove empty rows, optional deduplication/numeric conversion.

    deduplicate_by=None keeps duplicates, [] deduplicates complete rows, a list uses those columns.
    Leading-zero identifiers remain text. Source file is never overwritten. Formulas become cached values.
    """
    target = new_path(output, ".xlsx")
    headers, rows, warnings = read_dataset(path, sheet, encoding, delimiter)
    if deduplicate_by is not None:
        require_columns(headers, deduplicate_by)
    cleaned = []; seen = set(); blanks = duplicates = 0
    for source in rows:
        row = {k:(v.strip() if trim_text and isinstance(v,str) else v) for k,v in source.items()}
        if drop_empty_rows and all(empty(v) for v in row.values()):
            blanks += 1; continue
        if convert_numeric_text:
            row = {k:(number(v) if isinstance(v,str) and number(v) is not None else v) for k,v in row.items()}
        if deduplicate_by is not None:
            key = tuple(json.dumps(row[k],ensure_ascii=False,default=str) for k in (deduplicate_by or headers))
            if key in seen:
                duplicates += 1; continue
            seen.add(key)
        cleaned.append(row)
    result = save_office(target, workbook_for(headers,cleaned))
    result.update(input_rows=len(rows),output_rows=len(cleaned),empty_rows_removed=blanks,duplicates_removed=duplicates,warnings=warnings)
    return result

def grouped(headers, rows, group_by, value_column, aggregation):
    require_columns(headers,group_by+([value_column] if value_column else []))
    if not group_by or aggregation not in {"sum","mean","min","max","count"} or not value_column and aggregation!="count":
        raise ValueError("Provide group_by and value_column for sum/mean/min/max; count can omit value_column.")
    groups = defaultdict(list)
    for row in rows:
        key=tuple("" if empty(row[c]) else str(row[c]) for c in group_by)
        groups[key].append(row)
    if len(groups)>2000:
        raise ValueError("More than 2000 groups; use fewer grouping fields.")
    result=[]
    for key, items in sorted(groups.items()):
        nums=[n for r in items if value_column and (n:=number(r[value_column])) is not None]
        value = len(items) if aggregation=="count" else None if not nums else {"sum":math.fsum,"mean":statistics.mean,"min":min,"max":max}[aggregation](nums)
        result.append({**dict(zip(group_by,key)),"row_count":len(items),"numeric_count":len(nums),"value":value})
    return result

@server.tool(annotations=READ)
def summarize_office_data(path: str, group_by: list[str], value_column: str | None = None,
                           aggregation: str = "sum", sheet: str | None = None,
                           encoding: str = "utf-8-sig", delimiter: str = ",") -> dict:
    """Group XLSX/CSV by columns and compute sum/mean/min/max/count; returns up to 200 groups and exact totals."""
    headers, rows, warnings=read_dataset(path,sheet,encoding,delimiter)
    result=grouped(headers,rows,group_by,value_column,aggregation)
    return {"aggregation":aggregation,"groups":result[:200],"total_groups":len(result),"truncated":len(result)>200,"warnings":warnings}

@server.tool(annotations=WRITE)
def join_office_tables(left_path: str, right_path: str, output: str, keys: list[str],
                       how: str = "left", left_sheet: str | None = None, right_sheet: str | None = None,
                       encoding: str = "utf-8-sig", delimiter: str = ",") -> dict:
    """Join two XLSX/CSV tables by unique keys into a NEW XLSX. how=left|inner|outer.

    Both sides must have unique nonempty keys. Keys use exact type/value after trimming whitespace.
    Leading zeros remain significant. Overlapping non-key columns receive a _right suffix.
    """
    if how not in {"left","inner","outer"} or not keys:
        raise ValueError("Provide keys and how=left/inner/outer.")
    target=new_path(output,".xlsx")
    lh,lr,lw=read_dataset(left_path,left_sheet,encoding,delimiter)
    rh,rr,rw=read_dataset(right_path,right_sheet,encoding,delimiter)
    require_columns(lh,keys);require_columns(rh,keys)
    def index(rows):
        result={}
        for row in rows:
            values=[row[k].strip() if isinstance(row[k],str) else row[k] for k in keys]
            if any(empty(v) for v in values):
                raise ValueError("Join keys contain missing values.")
            key=tuple(json.dumps(v,ensure_ascii=False,default=str) for v in values)
            if key in result:
                raise ValueError("Join keys are not unique; aggregate or clean duplicates first.")
            result[key]=row
        return result
    li,ri=index(lr),index(rr)
    rename={c:(c+"_right" if c in lh else c) for c in rh if c not in keys}
    out_headers=lh+list(rename.values())
    if len(set(out_headers))!=len(out_headers):
        raise ValueError("Column suffix collision; rename input columns first.")
    selected=list(li) if how=="left" else [k for k in li if k in ri] if how=="inner" else list(dict.fromkeys([*li,*ri]))
    if len(selected)>MAX_ROWS:
        raise ValueError("Joined dataset exceeds row limit.")
    result_rows=[]
    for key in selected:
        left,right=li.get(key,{}),ri.get(key,{})
        result_rows.append({**left,**{k:right[k] for k in keys if k not in left and k in right},**{rename[c]:right.get(c) for c in rename}})
    result=save_office(target,workbook_for(out_headers,result_rows))
    result.update(rows=len(result_rows),matched_keys=len(li.keys()&ri.keys()),left_unmatched=len(li.keys()-ri.keys()),right_unmatched=len(ri.keys()-li.keys()),warnings=lw+rw)
    return result

@server.tool(annotations=WRITE)
def create_data_report(path: str, output: str, sheet: str | None = None,
                       group_by: list[str] | None = None, value_column: str | None = None,
                       aggregation: str = "sum", encoding: str = "utf-8-sig", delimiter: str = ",") -> dict:
    """Write a NEW XLSX report with data overview, numeric statistics, missing counts and optional grouped chart.

    No causal conclusions are generated. Report is based on cached formula values, not fresh calculation.
    Chart includes the first 20 sorted groups; the grouped sheet contains all supported groups.
    """
    target=new_path(output,".xlsx")
    headers,rows,warnings=read_dataset(path,sheet,encoding,delimiter)
    profile=profile_office_data(path,sheet,encoding,delimiter)
    book=workbook_for(["项目","数值"],[{"项目":"数据行数","数值":len(rows)},{"项目":"字段数","数值":len(headers)},{"项目":"重复行数","数值":profile["duplicate_rows"]}],"概览")
    stats=book.create_sheet("字段统计")
    stats.append(["字段","缺失","数值数量","非数值数量","合计","平均","中位数","最小","最大","总体标准差"])
    for f in profile["fields"]:
        stats.append([f.get(k) for k in ("name","missing","numeric_count","non_numeric","sum","mean","median","min","max","population_stddev")])
    if warnings:
        notes=book.create_sheet("注意事项")
        for text in warnings:
            notes.append([text])
    if group_by:
        groups=grouped(headers,rows,group_by,value_column,aggregation)
        ws=book.create_sheet("分组汇总");ws.append([*group_by,"记录数","数值数量",aggregation])
        for row in groups:
            ws.append([*[row[c] for c in group_by],row["row_count"],row["numeric_count"],row["value"]])
        if groups:
            chart=BarChart();chart.title=(value_column or "记录数")+" / "+aggregation
            chart.add_data(Reference(ws,min_col=len(group_by)+3,min_row=1,max_row=min(21,len(groups)+1)),titles_from_data=True)
            chart.set_categories(Reference(ws,min_col=1,min_row=2,max_row=min(21,len(groups)+1)))
            ws.add_chart(chart,"H2")
    for ws in book:
        ws.freeze_panes="A2"
        for row in ws:
            for cell in row:
                if isinstance(cell.value,str):cell.data_type="s"
        for cell in ws[1]:
            cell.font=Font(bold=True,color="FFFFFF");cell.fill=PatternFill("solid",fgColor="245A81")
    result=save_office(target,book);result.update(rows=len(rows),warnings=warnings)
    return result

if __name__ == "__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--check",action="store_true");parser.add_argument("--stdio",action="store_true")
    args=parser.parse_args()
    if args.check:
        print(json.dumps({"ok":True,"plugin":"office-data-insights"}))
    else:
        server.run(transport="stdio")

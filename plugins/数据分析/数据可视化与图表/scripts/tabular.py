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

def numeric_column(headers, rows, column):
    require_columns(headers, [column])
    values = [number(row[column]) for row in rows]
    return values, {"input_rows":len(rows), "missing":sum(empty(row[column]) for row in rows),
                    "non_numeric":sum(not empty(row[column]) and value is None for row,value in zip(rows,values))}

def export_frame(frame, output):
    if len(frame)>MAX_ROWS or len(frame.columns)>MAX_COLUMNS or frame.columns.has_duplicates:
        raise ValueError("Result exceeds 50000 rows/128 columns, or has colliding columns.")
    target=new_path(output,".xlsx")
    book=Workbook();ws=book.active;ws.title="数据"
    ws.append([str(c) for c in frame.columns])
    import pandas as pd
    for row in frame.itertuples(index=False,name=None):
        ws.append([None if pd.isna(v) else scalar(v.item() if hasattr(v,"item") else v) for v in row])
    for row in ws:
        for cell in row:
            if isinstance(cell.value,str):cell.data_type="s"
    ws.freeze_panes="A2";ws.auto_filter.ref=ws.dimensions
    result=save_office(target,book);result.update(rows=len(frame),columns=[str(c) for c in frame.columns]);return result

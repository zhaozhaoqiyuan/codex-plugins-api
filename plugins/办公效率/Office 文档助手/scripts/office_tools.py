"""Local Word, Excel and PowerPoint tools. No Office or service account required."""
import argparse
import json
import re
import zipfile
from pathlib import Path
from typing import Any
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from file_utils import input_path, new_path, save_office

server = FastMCP("office-suite", log_level="ERROR")
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)

@server.tool(annotations=WRITE)
def create_word(output: str, title: str, paragraphs: list[str],
                tables: list[list[list[str]]] | None = None) -> dict:
    """Create a new DOCX with a title, paragraphs and optional tables. Never overwrite."""
    from docx import Document
    from docx.shared import Pt
    from docx.oxml.ns import qn
    p = new_path(output, ".docx")
    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal.font.size = Pt(11)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    doc.add_heading(title, 0)
    for text in paragraphs:
        doc.add_paragraph(text)
    for rows in tables or []:
        if not rows:
            continue
        columns = max(map(len, rows))
        if columns > 100 or len(rows) > 10000:
            raise ValueError("Table exceeds supported size.")
        table = doc.add_table(rows=len(rows), cols=columns)
        table.style = "Table Grid"
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                table.cell(i, j).text = str(value)
    return save_office(p, doc)

@server.tool(annotations=WRITE)
def create_excel(output: str, sheets: dict[str, list[list[Any]]]) -> dict:
    """Create a new XLSX from named sheets and row arrays. Formula strings are stored, not calculated."""
    from openpyxl import Workbook
    p = new_path(output, ".xlsx")
    if not sheets:
        raise ValueError("Provide at least one worksheet.")
    book = Workbook()
    book.remove(book.active)
    for name, rows in sheets.items():
        if len(rows) > 10000 or any(len(row) > 256 for row in rows):
            raise ValueError("Maximum 10000 rows and 256 columns per sheet.")
        sheet = book.create_sheet(name)
        for row in rows:
            sheet.append(row)
        sheet.freeze_panes = "A2"
        if rows:
            sheet.auto_filter.ref = sheet.dimensions
    result = save_office(p, book)
    result["warnings"] = ["Formulas are preserved; open in Excel or another calculation engine to calculate results."]
    return result

@server.tool(annotations=WRITE)
def edit_excel(path: str, output: str, changes: list[dict[str, Any]]) -> dict:
    """Save changes to a NEW XLSX. Each change contains sheet, cell (e.g. B2), and value."""
    from openpyxl import load_workbook
    source = input_path(path, {".xlsx"})
    p = new_path(output, ".xlsx")
    if len(changes) > 10000:
        raise ValueError("Too many cell changes.")
    book = load_workbook(source)
    for change in changes:
        cell = str(change["cell"])
        if not re.fullmatch(r"[A-Za-z]{1,3}[1-9][0-9]{0,6}", cell):
            raise ValueError("Use a single Excel cell address.")
        book[change["sheet"]][cell] = change["value"]
    result = save_office(p, book)
    result["warnings"] = ["Formulas are not recalculated."]
    return result

@server.tool(annotations=WRITE)
def create_powerpoint(output: str, slides: list[dict[str, Any]]) -> dict:
    """Create a new PPTX. Each slide has title and bullets (list of text strings)."""
    from pptx import Presentation
    from pptx.util import Pt
    p = new_path(output, ".pptx")
    if not 1 <= len(slides) <= 200:
        raise ValueError("Provide between 1 and 200 slides.")
    deck = Presentation()
    for spec in slides:
        slide = deck.slides.add_slide(deck.slide_layouts[1])
        slide.shapes.title.text = str(spec.get("title", ""))
        frame = slide.placeholders[1].text_frame
        frame.clear()
        for i, text in enumerate(spec.get("bullets", [])):
            para = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            para.text = str(text)
        for shape in slide.shapes:
            if shape.has_text_frame:
                for para in shape.text_frame.paragraphs:
                    for run in para.runs:
                        run.font.name = "Microsoft YaHei"
                        run.font.size = Pt(28 if shape == slide.shapes.title else 20)
    return save_office(p, deck)

@server.tool(annotations=READ)
def read_office(path: str, max_rows: int = 200) -> dict:
    """Read DOCX paragraphs/tables, XLSX cells/formulas, or PPTX slide text. Reports truncation."""
    p = input_path(path, {".docx", ".xlsx", ".pptx"})
    if not 1 <= max_rows <= 10000:
        raise ValueError("max_rows must be between 1 and 10000.")
    with zipfile.ZipFile(p) as archive:
        entries = archive.infolist()
        if len(entries) > 10000 or sum(e.file_size for e in entries) > 100 * 1024 * 1024:
            raise ValueError("Expanded Office archive exceeds supported size.")
    if p.suffix.lower() == ".docx":
        from docx import Document
        doc = Document(p)
        paragraphs = [para.text for para in doc.paragraphs]
        tables = [[[cell.text for cell in row.cells] for row in t.rows[:max_rows]] for t in doc.tables]
        return {"paragraphs": paragraphs[:max_rows], "tables": tables,
                "truncated": len(paragraphs) > max_rows or any(len(t.rows) > max_rows for t in doc.tables)}
    if p.suffix.lower() == ".xlsx":
        from openpyxl import load_workbook
        book = load_workbook(p, read_only=True, data_only=False)
        try:
            result = {}
            truncated = False
            for sheet in book:
                result[sheet.title] = list(sheet.iter_rows(max_row=min(sheet.max_row, max_rows),
                                                         max_col=min(sheet.max_column, 256), values_only=True))
                truncated |= sheet.max_row > max_rows or sheet.max_column > 256
            return {"sheets": result, "truncated": truncated, "formulas_calculated": False}
        finally:
            book.close()
    from pptx import Presentation
    deck = Presentation(p)
    return {"slides": [{"number": i + 1, "text": [s.text for s in slide.shapes if s.has_text_frame]}
                       for i, slide in enumerate(list(deck.slides)[:max_rows])],
            "truncated": len(deck.slides) > max_rows}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stdio", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--request", type=Path)
    args = parser.parse_args()
    if args.check:
        import docx, openpyxl, pptx
        print(json.dumps({"ok": True, "plugin": "office-suite"}))
    elif args.request:
        spec = json.loads(args.request.read_text(encoding="utf-8"))
        functions = {f.__name__: f for f in (create_word, create_excel, edit_excel, create_powerpoint, read_office)}
        print(json.dumps(functions[spec["tool"]](**spec.get("arguments", {})), ensure_ascii=False, default=str))
    else:
        server.run(transport="stdio")

if __name__ == "__main__":
    main()

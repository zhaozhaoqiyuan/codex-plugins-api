"""Word templates and formatting using python-docx and MIT upstream table helpers."""
import argparse
import json
import re
import zipfile
from typing import Any
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from file_utils import input_path, new_path, save_office
from vendor.word_tables import apply_alternating_row_shading, highlight_header_row

server = FastMCP("word-workbench", log_level="ERROR")
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)

def load_doc(path):
    source = input_path(path, {".docx"})
    with zipfile.ZipFile(source) as archive:
        if sum(x.file_size for x in archive.infolist()) > 100 * 1024 * 1024:
            raise ValueError("Expanded DOCX exceeds 100 MiB.")
    return Document(source)

def all_paragraphs(doc):
    def walk(container):
        yield from container.paragraphs
        for table in container.tables:
            visited = set()
            for row in table.rows:
                for cell in row.cells:
                    if cell._tc not in visited:
                        visited.add(cell._tc)
                        yield from walk(cell)
    yield from walk(doc)
    for section in doc.sections:
        for name in ("header", "footer", "first_page_header", "first_page_footer", "even_page_header", "even_page_footer"):
            part = getattr(section, name)
            if not part.is_linked_to_previous:
                yield from walk(part)

def replace_across_runs(paragraph, needle, replacement):
    """Preserve unaffected runs and use the first matched run's format for inserted text."""
    count = 0
    positions = [m.start() for m in re.finditer(re.escape(needle), paragraph.text)]
    for start in reversed(positions):
        end = start + len(needle)
        spans = []
        cursor = 0
        for run in paragraph.runs:
            spans.append((cursor, cursor + len(run.text), run))
            cursor += len(run.text)
        touched = [(a, b, r) for a, b, r in spans if a < end and b > start]
        if not touched:
            continue
        first_a, _, first = touched[0]
        last_a, _, last = touched[-1]
        prefix = first.text[:start-first_a]
        suffix = last.text[end-last_a:]
        first.text = prefix + replacement + suffix if first is last else prefix + replacement
        if first is not last:
            for _, _, run in touched[1:-1]:
                run.text = ""
            last.text = suffix
        count += 1
    return count

def style_document(doc, font_name="Microsoft YaHei", font_size=11):
    for name in ["Normal", "Title", "Subtitle", "Heading 1", "Heading 2", "Heading 3"]:
        style = doc.styles[name]
        style.font.name = font_name
        style.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), font_name)
        if name == "Normal":
            style.font.size = Pt(font_size)
            style.paragraph_format.space_after = Pt(6)
            style.paragraph_format.line_spacing = 1.25

@server.tool(annotations=WRITE)
def create_business_document(output: str, title: str, sections: list[dict[str, Any]],
                             subtitle: str = "", header: str = "", footer: str = "",
                             author: str = "", font_name: str = "Microsoft YaHei") -> dict:
    """Create a NEW DOCX with sections, bullets, tables, header/footer and page numbers.

    Each section: heading, paragraphs (strings), bullets (strings), table (row arrays).
    Uses editable Word styles; never overwrites an existing file.
    """
    target = new_path(output, ".docx")
    if len(sections) > 100:
        raise ValueError("Maximum 100 sections.")
    doc = Document()
    doc.core_properties.title = title
    doc.core_properties.author = author
    style_document(doc, font_name)
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(2.2)
    sec.left_margin = sec.right_margin = Cm(2.5)
    sec.header.paragraphs[0].text = header
    fp = sec.footer.paragraphs[0]
    fp.text = footer + ("  |  " if footer else "")
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    fp._p.append(field)
    doc.add_heading(title, 0)
    if subtitle:
        doc.add_paragraph(subtitle, "Subtitle")
    for spec in sections:
        if spec.get("heading"):
            doc.add_heading(str(spec["heading"]), 1)
        for text in spec.get("paragraphs", []):
            doc.add_paragraph(str(text))
        for text in spec.get("bullets", []):
            doc.add_paragraph(str(text), "List Bullet")
        rows = spec.get("table", [])
        if rows:
            cols = max(map(len, rows))
            if not 1 <= cols <= 30 or len(rows) > 2000:
                raise ValueError("Table limit: 2000 rows / 30 columns.")
            table = doc.add_table(rows=len(rows), cols=cols)
            table.style = "Table Grid"
            for i, row in enumerate(rows):
                for j, text in enumerate(row):
                    table.cell(i, j).text = str(text)
            apply_alternating_row_shading(table)
            highlight_header_row(table)
    return save_office(target, doc)

@server.tool(annotations=WRITE)
def fill_word_template(path: str, output: str, fields: dict[str, str], strict: bool = True) -> dict:
    """Fill literal {{field}} placeholders, including split runs, tables and headers/footer.

    Saves a NEW DOCX. strict=True rejects any supplied key that was not found.
    Inserted text inherits its first run's formatting. Text boxes and tracked changes are not processed.
    """
    target = new_path(output, ".docx")
    if not fields or len(fields) > 500:
        raise ValueError("Provide 1-500 template fields.")
    doc = load_doc(path)
    counts = {}
    paragraphs = list(all_paragraphs(doc))
    for key, value in fields.items():
        needle = "{{" + key + "}}"
        counts[key] = sum(replace_across_runs(p, needle, value) for p in paragraphs)
    missing = [k for k, v in counts.items() if not v]
    if strict and missing:
        raise ValueError("Template keys not found: " + ", ".join(missing))
    result = save_office(target, doc)
    result.update(replacements=counts, missing_keys=missing)
    return result

@server.tool(annotations=WRITE)
def format_word_document(path: str, output: str, replacements: dict[str, str] | None = None,
                         font_name: str = "Microsoft YaHei", font_size: int = 11,
                         header: str | None = None, footer: str | None = None,
                         color: str = "245A81") -> dict:
    """Reformat a NEW copy: document styles, margins, table header/zebra colors, optional text replacements.

    Content and original file are retained. Changing styles does not remove explicit formatting on every run.
    Header/footer, when supplied, replace those areas on every section.
    """
    if not 8 <= font_size <= 36 or not re.fullmatch(r"[0-9A-Fa-f]{6}", color):
        raise ValueError("Check font_size (8-36) and six-digit RGB color.")
    target = new_path(output, ".docx")
    doc = load_doc(path)
    style_document(doc, font_name, font_size)
    counts = {}
    for old, new in (replacements or {}).items():
        if not old:
            raise ValueError("Replacement text must not be empty.")
        counts[old] = sum(replace_across_runs(p, old, new) for p in all_paragraphs(doc))
    for section in doc.sections:
        section.top_margin = section.bottom_margin = Cm(2.2)
        section.left_margin = section.right_margin = Cm(2.5)
        if header is not None:
            section.header.paragraphs[0].text = header
        if footer is not None:
            section.footer.paragraphs[0].text = footer
    for table in doc.tables:
        apply_alternating_row_shading(table)
        highlight_header_row(table, header_color=color)
    result = save_office(target, doc)
    result["replacements"] = counts
    return result

@server.tool(annotations=READ)
def inspect_word_document(path: str, max_items: int = 200) -> dict:
    """Read heading outline, paragraphs, tables, header/footer and literal template fields."""
    if not 1 <= max_items <= 2000:
        raise ValueError("max_items must be 1-2000.")
    doc = load_doc(path)
    paragraphs = list(all_paragraphs(doc))
    return {"title": doc.core_properties.title, "paragraph_count": len(doc.paragraphs),
            "outline": [{"text": p.text, "style": p.style.name} for p in doc.paragraphs if p.style.name.startswith("Heading")][:max_items],
            "paragraphs": [p.text for p in paragraphs[:max_items]],
            "tables": [[[c.text for c in row.cells[:30]] for row in t.rows[:max_items]] for t in doc.tables[:20]],
            "template_fields": sorted(set(re.findall(r"\{\{([^{}]+)\}\}", "\n".join(p.text for p in paragraphs)))),
            "truncated": len(paragraphs) > max_items}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stdio", action="store_true")
    args = parser.parse_args()
    if args.check:
        print(json.dumps({"ok": True, "plugin": "word-workbench"}))
    else:
        server.run(transport="stdio")

"""Local PDF operations; no OCR or external account."""
import argparse
import io
import json
from pathlib import Path
from xml.sax.saxutils import escape
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from pypdf import PdfReader, PdfWriter
from file_utils import input_path, new_path, save_new

server = FastMCP("pdf-toolkit", log_level="ERROR")
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)

def reader(path):
    doc = PdfReader(input_path(path, {".pdf"}))
    if doc.is_encrypted:
        raise ValueError("Encrypted PDF is unsupported; provide a decrypted copy.")
    if len(doc.pages) > 2000:
        raise ValueError("PDF exceeds 2000 pages.")
    return doc

def page_indices(pages, count):
    if not pages or len(pages) > 2000 or any(type(n) is not int or n < 1 or n > count for n in pages):
        raise ValueError("Pages must be valid 1-based page numbers.")
    return [n - 1 for n in pages]

@server.tool(annotations=READ)
def pdf_info(path: str) -> dict:
    """Return page count and document metadata for an unencrypted local PDF."""
    doc = reader(path)
    return {"pages": len(doc.pages), "metadata": {str(k): str(v) for k, v in (doc.metadata or {}).items()}}

@server.tool(annotations=READ)
def pdf_extract(path: str, start_page: int = 1, end_page: int | None = None, max_chars: int = 100000) -> dict:
    """Extract text from a page range. No OCR. Reports truncation and next page to read."""
    doc = reader(path)
    end_page = len(doc.pages) if end_page is None else end_page
    if not 1 <= start_page <= end_page <= len(doc.pages) or not 1 <= max_chars <= 1000000:
        raise ValueError("Check page range and max_chars.")
    result = []
    remaining = max_chars
    truncated = False
    next_page = None
    for number in range(start_page, end_page + 1):
        text = doc.pages[number - 1].extract_text() or ""
        if len(text) > remaining:
            truncated = True
            next_page = number
            result.append({"page": number, "text": text[:remaining], "truncated": True})
            break
        result.append({"page": number, "text": text, "truncated": False})
        remaining -= len(text)
        if remaining == 0 and number < end_page:
            truncated = True
            next_page = number + 1
            break
    return {"pages": result, "truncated": truncated, "next_page": next_page,
            "warnings": [] if any(p["text"].strip() for p in result) else ["No text found; OCR may be needed."]}

@server.tool(annotations=WRITE)
def pdf_merge(paths: list[str], output: str) -> dict:
    """Merge 1-100 local PDFs into a new PDF in the given order. Never overwrite inputs."""
    if not 1 <= len(paths) <= 100:
        raise ValueError("Provide between 1 and 100 input files.")
    p = new_path(output, ".pdf")
    writer = PdfWriter()
    total = 0
    for source in paths:
        doc = reader(source)
        total += len(doc.pages)
        if total > 2000:
            raise ValueError("Merged result exceeds 2000 pages.")
        writer.append(doc)
    buf = io.BytesIO()
    writer.write(buf)
    return {**save_new(p, buf.getvalue()), "pages": total}

@server.tool(annotations=WRITE)
def pdf_split(path: str, pages: list[int], output: str) -> dict:
    """Export selected 1-based pages, in supplied order, to a new PDF."""
    p = new_path(output, ".pdf")
    doc = reader(path)
    writer = PdfWriter()
    for index in page_indices(pages, len(doc.pages)):
        writer.add_page(doc.pages[index])
    buf = io.BytesIO()
    writer.write(buf)
    return {**save_new(p, buf.getvalue()), "pages": len(pages)}

@server.tool(annotations=WRITE)
def pdf_render(path: str, page: int, output: str, scale: float = 1.5) -> dict:
    """Render one PDF page to a new PNG using bundled PDFium. No Poppler installation needed."""
    import pypdfium2 as pdfium
    p = new_path(output, ".png")
    source = input_path(path, {".pdf"})
    if not 0.5 <= scale <= 3:
        raise ValueError("Scale must be between 0.5 and 3.")
    doc = pdfium.PdfDocument(source)
    selected = None
    try:
        index = page_indices([page], len(doc))[0]
        selected = doc[index]
        width, height = selected.get_size()
        if width * height * scale * scale > 25_000_000:
            raise ValueError("Rendered page exceeds 25 megapixels; reduce scale.")
        bitmap = selected.render(scale=scale)
        try:
            image = bitmap.to_pil()
            buf = io.BytesIO()
            image.save(buf, format="PNG")
            result = save_new(p, buf.getvalue())
            result.update(width=image.width, height=image.height)
            return result
        finally:
            bitmap.close()
    finally:
        if selected is not None:
            selected.close()
        doc.close()

@server.tool(annotations=WRITE)
def pdf_create(output: str, title: str, paragraphs: list[str]) -> dict:
    """Create a new PDF from Chinese or Latin text, using a Chinese CID font."""
    from reportlab.pdfgen.canvas import Canvas
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.cidfonts import UnicodeCIDFont
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
    from reportlab.lib.pagesizes import A4
    p = new_path(output, ".pdf")
    if len(title) + sum(map(len, paragraphs)) > 1_000_000:
        raise ValueError("Text exceeds 1 million characters.")
    pdfmetrics.registerFont(UnicodeCIDFont("STSong-Light"))
    normal = ParagraphStyle("CJK", fontName="STSong-Light", fontSize=11, leading=17, wordWrap="CJK")
    heading = ParagraphStyle("TitleCJK", parent=normal, fontSize=20, leading=28, spaceAfter=16)
    story = [Paragraph(escape(title), heading)]
    for text in paragraphs:
        story += [Paragraph(escape(text).replace("\n", "<br/>"), normal), Spacer(1, 9)]
    buf = io.BytesIO()
    SimpleDocTemplate(buf, pagesize=A4, title=title, author="").build(story)
    return save_new(p, buf.getvalue())

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--stdio", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--request", type=Path)
    args = parser.parse_args()
    if args.check:
        import pypdfium2, reportlab
        print(json.dumps({"ok": True, "plugin": "pdf-toolkit"}))
    elif args.request:
        spec = json.loads(args.request.read_text(encoding="utf-8"))
        functions = {f.__name__: f for f in (pdf_info, pdf_extract, pdf_merge, pdf_split, pdf_render, pdf_create)}
        print(json.dumps(functions[spec["tool"]](**spec.get("arguments", {})), ensure_ascii=False))
    else:
        server.run(transport="stdio")

if __name__ == "__main__":
    main()

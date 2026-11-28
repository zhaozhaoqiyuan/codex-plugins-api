"""Editable business presentations with local charts, tables and template reuse."""
import argparse
import json
import re
import zipfile
from typing import Any
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from file_utils import input_path, new_path, save_office
from vendor.chart_tools import register_chart_tools

server = FastMCP("presentation-workbench", log_level="ERROR")
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
THEMES = {"blue": ("18354A", "167D9A", "F4F7FA"), "green": ("163E35", "277D60", "F4F8F4"),
          "charcoal": ("20252C", "A65C32", "FAF8F5")}

def load_presentation(path):
    source = input_path(path, {".pptx"})
    with zipfile.ZipFile(source) as archive:
        if sum(x.file_size for x in archive.infolist()) > 100 * 1024 * 1024:
            raise ValueError("Expanded PPTX exceeds 100 MiB.")
    return Presentation(source)

def textbox(slide, text, x, y, w, h, size=20, color="18354A", bold=False):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    box.text_frame.word_wrap = True
    box.text_frame.margin_left = box.text_frame.margin_right = 0
    for i, line in enumerate(str(text).split("\n")):
        p = box.text_frame.paragraphs[0] if i == 0 else box.text_frame.add_paragraph()
        p.text = line
        p.space_after = Pt(10)
        for run in p.runs:
            run.font.name = "Microsoft YaHei"
            run.font.size = Pt(size)
            run.font.bold = bold
            run.font.color.rgb = RGBColor.from_string(color)
    return box

def chart_data(spec):
    categories, series = spec.get("categories", []), spec.get("series", [])
    if not 1 <= len(categories) <= 50 or not 1 <= len(series) <= 8:
        raise ValueError("Chart requires 1-50 categories and 1-8 series.")
    data = CategoryChartData()
    data.categories = list(map(str, categories))
    for s in series:
        values = s["values"]
        if len(values) != len(categories) or any(isinstance(v, bool) or not isinstance(v, (int, float)) for v in values):
            raise ValueError("Each numeric series must match category count.")
        data.add_series(str(s["name"]), values)
    return data

@server.tool(annotations=WRITE)
def build_business_presentation(output: str, title: str, slides: list[dict[str, Any]],
                                theme: str = "blue", subtitle: str = "",
                                template: str | None = None) -> dict:
    """Create a NEW PPTX with a cover and editable content, two_columns, chart, table or image slides.

    Common keys: title, layout, notes. content: bullets; two_columns: left_title/right_title,
    left/right (string lists); chart: categories, series=[{name,values}], chart_type=bar|line|pie;
    table: rows (first row is header); image: image_path, caption. theme=blue|green|charcoal.
    A template contributes its theme/masters; new slides are appended after existing slides.
    """
    if theme not in THEMES or not 1 <= len(slides) <= 100:
        raise ValueError("Select a supported theme and 1-100 slides.")
    target = new_path(output, ".pptx")
    deck = load_presentation(template) if template else Presentation()
    if not template:
        deck.slide_width, deck.slide_height = Inches(13.333), Inches(7.5)
    width, height = deck.slide_width / Inches(1), deck.slide_height / Inches(1)
    if width < 8 or height < 5:
        raise ValueError("Template must be at least 8 by 5 inches.")
    # Fit fixed coordinates to the selected template size.
    sx, sy = width / 13.333, height / 7.5
    dark, accent, background = THEMES[theme]
    blank = next((layout for layout in deck.slide_layouts if len(layout.placeholders) == 0), deck.slide_layouts[-1])
    def new_slide(label):
        slide = deck.slides.add_slide(blank)
        for placeholder in list(slide.placeholders):
            placeholder._element.getparent().remove(placeholder._element)
        slide.background.fill.solid()
        slide.background.fill.fore_color.rgb = RGBColor.from_string(background)
        shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, deck.slide_width, Inches(.12*sy))
        shape.fill.solid(); shape.fill.fore_color.rgb = RGBColor.from_string(accent)
        shape.line.fill.background()
        textbox(slide, label, .65*sx, .45*sy, 12*sx, .8*sy, 30, dark, True)
        textbox(slide, str(len(deck.slides)), 12*sx, 7.05*sy, .7*sx, .25*sy, 10, accent)
        return slide
    cover = new_slide("")
    textbox(cover, title, .8*sx, 2*sy, 11.5*sx, 1.8*sy, 38, dark, True)
    textbox(cover, subtitle, .85*sx, 4.2*sy, 11.5*sx, 1*sy, 20, accent)
    for spec in slides:
        slide = new_slide(str(spec.get("title", "")))
        layout = spec.get("layout", "content")
        if layout == "content":
            bullets = spec.get("bullets", [])
            if len(bullets) > 9:
                raise ValueError("Maximum 9 bullets; split dense content across slides.")
            textbox(slide, "\n".join("• " + str(t) for t in bullets), .8*sx, 1.65*sy, 11.7*sx, 4.8*sy, 22, dark)
        elif layout == "two_columns":
            for x, key in [(.8, "left"), (6.9, "right")]:
                textbox(slide, spec.get(key+"_title", ""), x*sx, 1.6*sy, 5.4*sx, .6*sy, 23, accent, True)
                textbox(slide, "\n".join("• "+str(t) for t in spec.get(key, [])), x*sx, 2.4*sy, 5.4*sx, 3.9*sy, 19, dark)
        elif layout == "chart":
            kind = spec.get("chart_type", "bar")
            kinds = {"bar": XL_CHART_TYPE.COLUMN_CLUSTERED, "line": XL_CHART_TYPE.LINE, "pie": XL_CHART_TYPE.PIE}
            if kind not in kinds:
                raise ValueError("chart_type must be bar, line or pie.")
            data = chart_data(spec)
            if kind == "pie" and len(spec["series"]) != 1:
                raise ValueError("Pie charts require exactly one series.")
            chart = slide.shapes.add_chart(kinds[kind], Inches(.8*sx), Inches(1.7*sy), Inches(11.7*sx), Inches(4.8*sy), data).chart
            chart.has_legend = True
            chart.legend.position = XL_LEGEND_POSITION.BOTTOM
            chart.chart_style = 10
        elif layout == "table":
            rows = spec.get("rows", [])
            if not rows or not 1 <= len(rows) <= 12 or not 1 <= max(map(len, rows)) <= 8:
                raise ValueError("Slide tables support 1-12 rows and 1-8 columns.")
            table = slide.shapes.add_table(len(rows), max(map(len, rows)), Inches(.8*sx), Inches(1.7*sy), Inches(11.7*sx), Inches(4.8*sy)).table
            for i, row in enumerate(rows):
                for j, value in enumerate(row):
                    cell = table.cell(i,j); cell.text = str(value)
                    cell.fill.solid(); cell.fill.fore_color.rgb = RGBColor.from_string(accent if i == 0 else ("FFFFFF" if i % 2 else "E8EFF4"))
                    for p in cell.text_frame.paragraphs:
                        for r in p.runs:
                            r.font.name = "Microsoft YaHei"; r.font.size = Pt(16); r.font.bold = i == 0
                            r.font.color.rgb = RGBColor.from_string("FFFFFF" if i == 0 else dark)
        elif layout == "image":
            from PIL import Image
            image = input_path(spec["image_path"], {".png", ".jpg", ".jpeg"})
            with Image.open(image) as im:
                iw, ih = im.size
            scale = min(11.7*sx/iw, 4.5*sy/ih)
            w, h = iw*scale, ih*scale
            slide.shapes.add_picture(str(image), Inches((width-w)/2), Inches(1.6*sy), width=Inches(w), height=Inches(h))
            textbox(slide, spec.get("caption", ""), .8*sx, 6.35*sy, 11.7*sx, .5*sy, 13, accent)
        else:
            raise ValueError("Unsupported slide layout.")
        if spec.get("notes"):
            slide.notes_slide.notes_text_frame.text = str(spec["notes"])
    result = save_office(target, deck)
    result["slides"] = len(deck.slides)
    result["warnings"] = ["Editable PPTX created; verify long text and font substitution in your presentation software."]
    return result

def each_text_frame(slide):
    for shape in slide.shapes:
        if shape.has_text_frame:
            yield shape.text_frame
        if shape.has_table:
            for row in shape.table.rows:
                for cell in row.cells:
                    yield cell.text_frame

@server.tool(annotations=WRITE)
def replace_presentation_text(path: str, output: str, replacements: dict[str, str]) -> dict:
    """Replace literal text across runs in slide text boxes and tables, preserving unaffected formatting; save NEW copy."""
    from word_replacement import replace_runs
    if not replacements or any(not k for k in replacements):
        raise ValueError("Provide nonempty replacement keys.")
    target = new_path(output, ".pptx")
    deck = load_presentation(path)
    counts = {k: 0 for k in replacements}
    for slide in deck.slides:
        for frame in each_text_frame(slide):
            for p in frame.paragraphs:
                for old, new in replacements.items():
                    counts[old] += replace_runs(p, old, new)
    result = save_office(target, deck)
    result["replacements"] = counts
    return result

@server.tool(annotations=WRITE)
def update_presentation_chart(path: str, output: str, slide: int, shape: int,
                               categories: list[str], series: list[dict[str, Any]]) -> dict:
    """Update an existing editable category chart using the upstream GongRzhe chart tool; save NEW copy.

    slide and shape are zero-based; inspect_presentation reports these indexes.
    """
    chart_data({"categories": categories, "series": series})
    target = new_path(output, ".pptx")
    deck = load_presentation(path)
    class Collector:
        def tool(self, **kwargs):
            return lambda fn: fn
    update = register_chart_tools(Collector(), {"local": deck}, lambda: "local", *([None]*5))
    result = update(slide, shape, categories, series, "local")
    if "error" in result:
        raise ValueError(result["error"])
    result.update(save_office(target, deck))
    return result

@server.tool(annotations=READ)
def inspect_presentation(path: str, max_slides: int = 100) -> dict:
    """Read slide text, editable chart indexes, table data and speaker notes."""
    if not 1 <= max_slides <= 200:
        raise ValueError("max_slides must be 1-200.")
    deck = load_presentation(path)
    result = []
    for i, slide in enumerate(list(deck.slides)[:max_slides]):
        result.append({"slide": i, "text": [f.text for f in each_text_frame(slide)],
                       "charts": [{"shape": j, "series": [s.name for s in sh.chart.series]} for j, sh in enumerate(slide.shapes) if sh.has_chart],
                       "notes": slide.notes_slide.notes_text_frame.text if slide.has_notes_slide else ""})
    return {"slide_count": len(deck.slides), "slides": result, "truncated": len(deck.slides)>max_slides}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--stdio", action="store_true")
    args = parser.parse_args()
    if args.check:
        print(json.dumps({"ok": True, "plugin": "presentation-workbench"}))
    else:
        server.run(transport="stdio")

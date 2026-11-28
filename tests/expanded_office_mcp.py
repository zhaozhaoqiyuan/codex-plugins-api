"""Observable function checks through real packaged stdio MCP servers, including installed caches."""
import asyncio
import csv
import json
import os
import pathlib
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from docx import Document
from openpyxl import load_workbook
from pptx import Presentation

ROOT = pathlib.Path(sys.argv[1]).resolve()
OUT = pathlib.Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=False)

def plugin_path(name):
    catalog_file = ROOT / ".agents/plugins/marketplace.json"
    if catalog_file.exists():
        catalog = json.loads(catalog_file.read_text(encoding="utf-8-sig"))
        return ROOT / next(p["source"]["path"] for p in catalog["plugins"] if p["name"] == name)
    direct = ROOT / "plugins" / "办公效率" / name
    if direct.exists():
        return direct
    candidates = list((ROOT / "plugins/cache/codex-plugins-api" / name).glob("*/.codex-plugin/plugin.json"))
    return max(candidates, key=lambda p:tuple(map(int,p.parent.parent.name.split(".")))).parent.parent

def data(result):
    if result.isError:
        raise AssertionError(str(result.content))
    if result.structuredContent is not None:
        payload = result.structuredContent
        # Some upstream SDKs wrap object output in a result field.
        if set(payload) == {"result"} and isinstance(payload["result"], dict):
            return payload["result"]
        return payload
    payload = json.loads(result.content[0].text)
    if isinstance(payload, dict) and payload.get("error"):
        raise AssertionError(payload)
    return payload

async def session(name, fn):
    plugin = plugin_path(name)
    params = StdioServerParameters(command="powershell.exe", args=["-NoProfile","-NonInteractive","-ExecutionPolicy","Bypass","-File",str(plugin/"scripts/run.ps1")], cwd=str(plugin), env=dict(os.environ,PYTHONUTF8="1"))
    async with stdio_client(params) as (reader, writer):
        async with ClientSession(reader, writer) as client:
            await client.initialize()
            schemas = (await client.list_tools()).tools
            (OUT/(name+"-schemas.json")).write_text(json.dumps([t.model_dump(mode="json") for t in schemas],ensure_ascii=False,indent=2),encoding="utf-8")
            print(name,"initialized",len(schemas),"tools",flush=True)
            await fn(client)

async def excel(client):
    filename=str(OUT/"Excel工作台.xlsx")
    data(await client.call_tool("create_workbook",{"path":filename,"sheets":["Data","Summary"]}))
    data(await client.call_tool("write_range",{"path":filename,"sheet":"Data","at":"A1","rows":[["部门","金额"],["销售",12],["技术",30],["销售",8]]}))
    data(await client.call_tool("write_range",{"path":filename,"sheet":"Summary","at":"A1","rows":[["合计"],["=SUM(Data!B2:B4)"]]}))
    read=data(await client.call_tool("read_range",{"path":filename,"sheet":"Summary","range":"A1:A2"}))
    (OUT/"excel-calculation-result.json").write_text(json.dumps(read,ensure_ascii=False,indent=2),encoding="utf-8")
    assert "50" in json.dumps(read),read
    data(await client.call_tool("format_range",{"path":filename,"sheet":"Data","range":"A1:B1","style":{"bold":True,"fill_color":"#245A81","font_color":"#FFFFFF"}}))
    data(await client.call_tool("create_chart",{"path":filename,"sheet":"Data","chart_type":"column","source":"A1:B4","at":"D2","options":{"title":"部门金额"}}))
    data(await client.call_tool("create_pivot_table",{"path":filename,"sheet":"Summary","at":"D1","source":"Data!A1:B4","row_fields":["部门"],"value_fields":[{"field":"金额","function":"sum"}]}))
    data(await client.call_tool("sort_range",{"path":filename,"sheet":"Data","range":"A1:B4","sort_by":[{"column":"金额","order":"descending"}]}))
    book=load_workbook(filename)
    assert book["Data"]["B2"].value==30 and book["Data"]["A1"].font.bold
    assert len(book["Data"]._charts)==1 and len(book["Summary"]._pivots)==1
    values=list(book["Summary"].iter_rows(min_col=4,max_col=5,max_row=5,values_only=True))
    assert any(20 in row for row in values) and any(30 in row for row in values),values
    book.close()
    copied=str(OUT/"Excel副本.xlsx")
    original=pathlib.Path(filename).read_bytes()
    data(await client.call_tool("copy_workbook",{"path":filename,"output":copied}))
    data(await client.call_tool("write_range",{"path":copied,"sheet":"Data","at":"B2","rows":[[99]]}))
    assert pathlib.Path(filename).read_bytes()==original
    rejected=await client.call_tool("create_workbook",{"path":filename})
    assert rejected.isError,"Existing workbook overwritten"
    print("EXCEL PASS: real SUM calculation, formatting, chart, native pivot totals, sorting, copy-before-edit and overwrite rejection",flush=True)

async def word(client):
    template = OUT/"合同模板.docx"
    doc = Document()
    p = doc.add_paragraph();p.add_run("欢迎 {{公").bold=True;p.add_run("司}}，联系人 {{姓名}}。")
    doc.add_table(rows=1,cols=1).cell(0,0).text="{{公司}}"
    doc.sections[0].header.paragraphs[0].text="{{公司}}"
    doc.save(template)
    original=template.read_bytes()
    filled=OUT/"合同填充.docx"
    result=data(await client.call_tool("fill_word_template",{"path":str(template),"output":str(filled),"fields":{"公司":"示例科技","姓名":"张三"}}))
    assert result["replacements"]=={"公司":3,"姓名":1},result
    assert "欢迎 示例科技，联系人 张三。" in Document(filled).paragraphs[0].text
    assert template.read_bytes()==original
    formatted=OUT/"合同排版.docx"
    data(await client.call_tool("format_word_document",{"path":str(filled),"output":str(formatted),"replacements":{"张三":"李四"},"header":"客户项目"}))
    assert "李四" in Document(formatted).paragraphs[0].text
    report=OUT/"商务报告.docx"
    data(await client.call_tool("create_business_document",{"output":str(report),"title":"工作汇报","header":"销售部","sections":[{"heading":"项目进展","paragraphs":["已完成接口联调。"],"bullets":["下周验收"],"table":[["事项","负责人"],["验收","李四"]]}]}))
    parsed=Document(report)
    assert len(parsed.tables)==1 and parsed.tables[0].rows[0].cells[0]._tc.tcPr is not None
    outline=data(await client.call_tool("inspect_word_document",{"path":str(report)}))
    assert outline["outline"][0]["text"]=="项目进展"
    rejected=await client.call_tool("fill_word_template",{"path":str(template),"output":str(OUT/"missing.docx"),"fields":{"不存在":"x"}})
    assert rejected.isError and not (OUT/"missing.docx").exists()
    print("WORD PASS: split-run/header/table template fields, preserved original, formatting, business report, missing-key rejection",flush=True)

async def powerpoint(client):
    from PIL import Image
    image=OUT/"示例.png";Image.new("RGB",(320,200),(70,130,170)).save(image)
    filename=OUT/"月度汇报.pptx"
    data(await client.call_tool("build_business_presentation",{"output":str(filename),"title":"月度汇报","slides":[
        {"title":"进展","bullets":["完成部署","准备验收"],"notes":"请确认验收日期。"},
        {"title":"对比","layout":"two_columns","left_title":"本月","left":["已交付"],"right_title":"下月","right":["继续迭代"]},
        {"title":"收入","layout":"chart","categories":["一月","二月"],"series":[{"name":"收入","values":[12,30]}]},
        {"title":"计划","layout":"table","rows":[["任务","负责人"],["验收","张三"]]},
        {"title":"示意图","layout":"image","image_path":str(image),"caption":"本地图片"}]}))
    p=Presentation(filename);assert len(p.slides)==6 and p.slides[1].notes_slide.notes_text_frame.text=="请确认验收日期。"
    original=filename.read_bytes()
    info=data(await client.call_tool("inspect_presentation",{"path":str(filename)}))
    chart=info["slides"][3]["charts"][0]["shape"]
    changed=OUT/"月度汇报-数据更新.pptx"
    data(await client.call_tool("update_presentation_chart",{"path":str(filename),"output":str(changed),"slide":3,"shape":chart,"categories":["一月","二月"],"series":[{"name":"收入","values":[20,40]}]}))
    assert list(Presentation(changed).slides[3].shapes[chart].chart.series[0].values)==[20,40]
    textchange=OUT/"月度汇报-改字.pptx"
    data(await client.call_tool("replace_presentation_text",{"path":str(filename),"output":str(textchange),"replacements":{"张三":"李四"}}))
    assert any("李四" in c.text for sh in Presentation(textchange).slides[4].shapes if sh.has_table for row in sh.table.rows for c in row.cells)
    assert filename.read_bytes()==original
    print("PPT PASS: five slide layouts, editable chart replacement, table text edit, notes and preserved original",flush=True)

async def insights(client):
    source=OUT/"客户数据.csv"
    with source.open("w",encoding="utf-8-sig",newline="") as f:
        csv.writer(f).writerows([["编号","部门","金额"],["001","销售","12"],["002","技术","30"],["001","销售","12"],["003","销售","1000"],["004","技术",""],["","",""]])
    original=source.read_bytes()
    profile=data(await client.call_tool("profile_office_data",{"path":str(source)}))
    assert profile["rows"]==6 and profile["duplicate_rows"]==1
    amount=next(x for x in profile["fields"] if x["name"]=="金额")
    assert amount["sum"]==1054 and amount["missing"]==2 and amount["outlier_count"]==1,amount
    cleaned=OUT/"清洗数据.xlsx"
    clean=data(await client.call_tool("clean_office_data",{"path":str(source),"output":str(cleaned),"deduplicate_by":["编号"],"convert_numeric_text":True}))
    assert clean["output_rows"]==4 and clean["duplicates_removed"]==1 and clean["empty_rows_removed"]==1,clean
    wb=load_workbook(cleaned);assert wb.active["A2"].value=="001";wb.close()
    grouped=data(await client.call_tool("summarize_office_data",{"path":str(cleaned),"group_by":["部门"],"value_column":"金额"}))
    assert {x["部门"]:x["value"] for x in grouped["groups"]}=={"销售":1012,"技术":30},grouped
    lookup=OUT/"客户匹配.csv"
    with lookup.open("w",encoding="utf-8-sig",newline="") as f:
        csv.writer(f).writerows([["编号","联系人"],["001","张三"],["002","李四"],["005","王五"]])
    joined=OUT/"匹配结果.xlsx"
    result=data(await client.call_tool("join_office_tables",{"left_path":str(cleaned),"right_path":str(lookup),"output":str(joined),"keys":["编号"],"how":"outer"}))
    assert result["rows"]==5 and result["matched_keys"]==2 and result["left_unmatched"]==2 and result["right_unmatched"]==1,result
    report=OUT/"数据分析报告.xlsx"
    data(await client.call_tool("create_data_report",{"path":str(cleaned),"output":str(report),"group_by":["部门"],"value_column":"金额"}))
    wb=load_workbook(report);assert len(wb["分组汇总"]._charts)==1 and "字段统计" in wb.sheetnames;wb.close()
    rejected=await client.call_tool("join_office_tables",{"left_path":str(source),"right_path":str(lookup),"output":str(OUT/"bad-join.xlsx"),"keys":["编号"]})
    assert rejected.isError and not (OUT/"bad-join.xlsx").exists()
    assert source.read_bytes()==original
    print("DATA PASS: exact sums/missing/duplicate/IQR counts, cleaned IDs, outer join counts, editable report chart, bad-join rejection",flush=True)

async def main():
    for name,fn in [("excel-workbench",excel),("word-workbench",word),("presentation-workbench",powerpoint),("office-data-insights",insights)]:
        await session(name,fn)
    cache=pathlib.Path(os.environ["CODEX_API_PLUGIN_CACHE"])
    cases={
        "excel-workbench":("copy_workbook",{"path":str(OUT/"Excel工作台.xlsx"),"output":str(OUT.parent/"outside-excel.xlsx")}),
        "word-workbench":("create_business_document",{"output":str(OUT.parent/"outside-word.docx"),"title":"blocked","sections":[]}),
        "presentation-workbench":("build_business_presentation",{"output":str(OUT.parent/"outside-ppt.pptx"),"title":"blocked","slides":[{"title":"blocked"}]}),
        "office-data-insights":("clean_office_data",{"path":str(OUT/"客户数据.csv"),"output":str(OUT.parent/"outside-data.xlsx")})
    }
    for name,(tool,args) in cases.items():
        config=cache/"config"/(name+".json")
        original=config.read_bytes()
        settings=json.loads(original.decode("utf-8-sig"));settings["allowedRoot"]=str(OUT)
        config.write_text(json.dumps(settings),encoding="utf-8")
        async def blocked(client):
            result=await client.call_tool(tool,args)
            assert result.isError,"Output outside allowedRoot was accepted"
            assert not pathlib.Path(args["output"]).exists()
        try:
            await session(name,blocked)
        finally:
            config.write_bytes(original)
    print("PATH CONFIG PASS: four real MCP servers reject output outside customer allowedRoot",flush=True)
    print("ALL EXPANDED OFFICE MCP CHECKS PASSED",flush=True)

asyncio.run(main())

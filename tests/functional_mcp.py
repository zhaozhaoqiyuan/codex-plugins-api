"""Integration checks against the packaged MCP launchers, not a model response."""
import asyncio, json, os, pathlib, uuid, sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=pathlib.Path(sys.argv[1]).resolve()
OUT=pathlib.Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
def data(result):
    if result.isError:
        raise AssertionError(str(result.content))
    if result.structuredContent is not None: return result.structuredContent
    return json.loads(result.content[0].text)
async def session(name, fn):
    catalog_file=ROOT/".agents/plugins/marketplace.json"
    if catalog_file.exists():
        catalog=json.loads(catalog_file.read_text(encoding="utf-8-sig"))
        plugin=ROOT/next(p["source"]["path"] for p in catalog["plugins"] if p["name"]==name)
    else:
        plugin=ROOT/"plugins"/"办公效率"/name
    if not plugin.exists():
        manifests=list((ROOT/"plugins/cache/codex-plugins-api"/name).glob("*/.codex-plugin/plugin.json"))
        plugin=max(manifests,key=lambda p:tuple(map(int,p.parent.parent.name.split(".")))).parent.parent
    env=dict(os.environ, PYTHONUTF8="1")
    params=StdioServerParameters(command="powershell.exe",
        args=["-NoProfile","-NonInteractive","-ExecutionPolicy","Bypass","-File",str(plugin/"scripts/run.ps1")],
        cwd=str(plugin), env=env)
    async with stdio_client(params) as (read,write):
        async with ClientSession(read,write) as client:
            await client.initialize()
            tools=await client.list_tools()
            print(name, "MCP initialized",len(tools.tools),"tools",flush=True)
            await fn(client)
async def office(client):
    word=str(OUT/"工作周报.docx")
    sheet=str(OUT/"数据汇总.xlsx")
    deck=str(OUT/"工作汇报.pptx")
    data(await client.call_tool("create_word",{"output":word,"title":"工作周报","paragraphs":["本周完成 API 插件部署。","下周继续测试。"],"tables":[[["项目","状态"],["安装","完成"]]]}))
    actual=data(await client.call_tool("read_office",{"path":word}))
    assert "工作周报" in str(actual) and "API" in str(actual),actual
    data(await client.call_tool("create_excel",{"output":sheet,"sheets":{"汇总":[["项目","金额"],["一",12],["二",30],["合计","=SUM(B2:B3)"]]}}))
    actual=data(await client.call_tool("read_office",{"path":sheet}))
    assert "=SUM(B2:B3)" in str(actual),actual
    edited=str(OUT/"数据汇总-修订.xlsx")
    data(await client.call_tool("edit_excel",{"path":sheet,"output":edited,"changes":[{"sheet":"汇总","cell":"B2","value":20}]}))
    edited_data=data(await client.call_tool("read_office",{"path":edited}))
    assert edited_data["sheets"]["汇总"][1][1]==20,edited_data
    original_data=data(await client.call_tool("read_office",{"path":sheet}))
    assert original_data["sheets"]["汇总"][1][1]==12,original_data
    data(await client.call_tool("create_powerpoint",{"output":deck,"slides":[{"title":"插件部署","bullets":["API 用户","中文内容验证"]},{"title":"验证结果","bullets":["本地 MCP 正常"]}]}))
    actual=data(await client.call_tool("read_office",{"path":deck}))
    assert len(actual["slides"])==2 and "中文内容验证" in str(actual),actual
    rejected=await client.call_tool("create_word",{"output":word,"title":"覆盖","paragraphs":[]})
    assert rejected.isError,"Existing output was overwritten"
    print("OFFICE PASS: DOCX/XLSX/PPTX roundtrip, formulas preserved, editing, overwrite rejection",flush=True)
async def pdf(client):
    first=str(OUT/"中文测试.pdf");second=str(OUT/"第二份.pdf")
    for filename,title in [(first,"中文 PDF 测试"),(second,"第二份 PDF")]:
        data(await client.call_tool("pdf_create",{"output":filename,"title":title,"paragraphs":["测试文字：API 模式本地运行。","Numbers 12345"]}))
    merged=str(OUT/"合并.pdf")
    result=data(await client.call_tool("pdf_merge",{"paths":[first,second],"output":merged}))
    assert result["pages"]==2,result
    split=str(OUT/"选页.pdf")
    data(await client.call_tool("pdf_split",{"path":merged,"pages":[2],"output":split}))
    assert data(await client.call_tool("pdf_info",{"path":split}))["pages"]==1
    extracted=data(await client.call_tool("pdf_extract",{"path":first}))
    assert "API" in str(extracted) and "中文" in str(extracted),extracted
    png=str(OUT/"PDF预览.png")
    rendered=data(await client.call_tool("pdf_render",{"path":first,"page":1,"output":png}))
    assert rendered["width"]>100 and pathlib.Path(png).stat().st_size>1000,rendered
    rejected=await client.call_tool("pdf_split",{"path":merged,"pages":[0],"output":str(OUT/"bad.pdf")})
    assert rejected.isError,"Invalid page accepted"
    print("PDF PASS: Chinese create/extract, merge/split, native rendering, invalid page rejection",flush=True)
async def markdown(client):
    for filename,expected in [("工作周报.docx","工作周报"),("数据汇总.xlsx","项目"),("工作汇报.pptx","中文内容验证"),("中文测试.pdf","API")]:
        result=data(await client.call_tool("convert_to_markdown",{"path":str(OUT/filename)}))
        assert expected in result["markdown"],result
    result=data(await client.call_tool("convert_to_markdown",{"path":str(OUT/"工作周报.docx"),"max_chars":10}))
    assert result["next_offset"]==10,result
    result2=data(await client.call_tool("convert_to_markdown",{"path":str(OUT/"工作周报.docx"),"offset":10}))
    full=data(await client.call_tool("convert_to_markdown",{"path":str(OUT/"工作周报.docx")}))
    assert result["markdown"]+result2["markdown"]==full["markdown"]
    rejected=await client.call_tool("convert_to_markdown",{"path":"https://example.com/test.pdf"})
    assert rejected.isError,"URL input accepted"
    print("MARKITDOWN PASS: four real formats, Chinese extraction, pagination, URL rejection",flush=True)
async def main():
    await session("office-suite",office)
    await session("pdf-toolkit",pdf)
    await session("markitdown",markdown)
    print("ALL FUNCTIONAL MCP CHECKS PASSED",flush=True)
asyncio.run(main())

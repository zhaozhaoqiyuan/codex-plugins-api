"""Real Codex MCP functional checks for the data-analysis category; no model calls."""
import asyncio,hashlib,json,math,os,pathlib,queue,shutil,subprocess,sys,threading,zipfile
from xml.etree import ElementTree as ET
from openpyxl import Workbook,load_workbook
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT=pathlib.Path(sys.argv[1]).resolve();OUT=pathlib.Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=False)
EXPECTED={'dataframe-workbench':['table-reshape'],'statistics-workbench':['statistical-analysis'],
          'data-visualization':['data-charts'],'xlsx-structure':['xlsx-audit'],
          'business-analysis':['business-metrics','business-analysis-report']}
def plugin_path(name):
    catalog=ROOT/'.agents/plugins/marketplace.json'
    if catalog.exists():
        data=json.loads(catalog.read_text(encoding='utf-8-sig'))
        return ROOT/next(p['source']['path'] for p in data['plugins'] if p['name']==name)
    candidates=list((ROOT/'plugins/cache/codex-plugins-api'/name).glob('*/.codex-plugin/plugin.json'))
    return max(candidates,key=lambda p:tuple(map(int,p.parent.parent.name.split('.')))).parent.parent
def payload(result):
    assert not result.isError,result.content
    value=result.structuredContent
    if value is None:value=json.loads(result.content[0].text)
    return value['result'] if isinstance(value,dict) and set(value)=={'result'} else value
async def rejected(client,name,args):
    result=await client.call_tool(name,args);assert result.isError,(name,result)
async def session(name,func,allowed=None):
    p=plugin_path(name);env=dict(os.environ,PYTHONUTF8='1')
    if allowed:env['CODEX_API_ALLOWED_ROOT']=str(allowed)
    params=StdioServerParameters(command='powershell.exe',args=['-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(p/'scripts/run.ps1')],cwd=str(p),env=env)
    async with stdio_client(params) as (reader,writer):
        async with ClientSession(reader,writer) as client:
            await client.initialize();tools=(await client.list_tools()).tools
            (OUT/(name+('-restricted' if allowed else '')+'-schemas.json')).write_text(json.dumps([t.model_dump(mode='json') for t in tools],ensure_ascii=False,indent=2),encoding='utf-8')
            print(name,'MCP initialized:',len(tools),'tools',flush=True);await func(client)

wide=OUT/'宽表.csv';wide.write_text('编号,部门,一月,二月\n001,销售,10,20\n002,技术,30,40\n003,销售,5,\n',encoding='utf-8-sig')
right=OUT/'人员.csv';right.write_text('编号,姓名\n001,甲\n002,乙\n',encoding='utf-8-sig')
statsfile=OUT/'样本.csv';statsfile.write_text('A,B,X,Y\n1,2,1,2\n2,4,2,4\n3,6,3,6\n4,8,4,8\n5,10,5,10\n,12,bad,12\nbad,,6,bad\n',encoding='utf-8-sig')
source_hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (wide,right,statsfile)}

async def reshape(c):
    long=OUT/'长表.xlsx';r=payload(await c.call_tool('melt_local_table',{'path':str(wide),'output':str(long),'id_columns':['编号','部门'],'value_columns':['一月','二月'],'variable_name':'月份','value_name':'销量'}));assert r['rows']==6,r
    book=load_workbook(long);rows=list(book.active.values);assert rows[1][0]=='001';book.close()
    pivot=OUT/'透视.xlsx';r=payload(await c.call_tool('pivot_local_table',{'path':str(long),'output':str(pivot),'index':['部门'],'column':'月份','value':'销量'}));assert r['rows']==2,r
    book=load_workbook(pivot);rows=list(book.active.values);hdr=rows[0];bydept={r[0]:dict(zip(hdr,r)) for r in rows[1:]};assert bydept['销售']['一月']==15 and bydept['技术']['二月']==40,rows;book.close()
    joined=OUT/'关联.xlsx';r=payload(await c.call_tool('join_local_tables',{'left_path':str(wide),'right_path':str(right),'output':str(joined),'keys':['编号'],'relationship':'one_to_one'}));assert r['rows']==3
    book=load_workbook(joined);rows=list(book.active.values);assert rows[1][0]=='001' and rows[1][-1]=='甲' and rows[3][-1] is None;book.close()
    duplicate=OUT/'重复键.csv';duplicate.write_text('编号,姓名\n001,甲\n001,乙\n',encoding='utf-8')
    await rejected(c,'join_local_tables',{'left_path':str(wide),'right_path':str(duplicate),'output':str(OUT/'拒绝关联.xlsx'),'keys':['编号']})
    await rejected(c,'melt_local_table',{'path':str(wide),'output':str(long),'id_columns':['编号'],'value_columns':['一月']})
    excessive=OUT/'过宽透视.csv';excessive.write_text('组,列,值\n'+''.join(f'a,k{i},{i}\n' for i in range(128)),encoding='utf-8')
    await rejected(c,'pivot_local_table',{'path':str(excessive),'output':str(OUT/'拒绝透视.xlsx'),'index':['组'],'column':'列','value':'值'})
    print('RESHAPE PASS: six long rows, exact pivot totals, leading-zero IDs, missing join, duplicate/overwrite/size rejection',flush=True)

async def stats(c):
    r=payload(await c.call_tool('mean_confidence_interval',{'path':str(statsfile),'column_name':'A'}));assert r['n']==5 and r['missing']==1 and r['non_numeric']==1,r
    assert math.isclose(r['mean'],3) and math.isclose(r['sample_sd'],math.sqrt(2.5)) and math.isclose(r['ci_low'],1.0367568385,abs_tol=1e-8),r
    r=payload(await c.call_tool('compare_numeric_samples',{'path':str(statsfile),'a_column':'A','b_column':'B','method':'paired'}));assert r['n_a']==5 and r['n_b']==5 and r['mean_difference_a_minus_b']==-3,r
    assert math.isclose(r['statistic'],-4.242640687119285) and math.isclose(r['p_value'],.0132355995636827,abs_tol=1e-10),r
    r=payload(await c.call_tool('compare_numeric_samples',{'path':str(statsfile),'a_column':'A','b_column':'B'}));assert r['n_a']==5 and r['n_b']==6 and r['mean_difference_a_minus_b']==-4 and r['degrees_of_freedom']>5,r
    r=payload(await c.call_tool('compare_numeric_samples',{'path':str(statsfile),'a_column':'A','b_column':'B','method':'mannwhitney'}));assert 0<r['p_value']<1 and 'ci_low' not in r,r
    for method in ['pearson','spearman']:
        r=payload(await c.call_tool('correlate_columns',{'path':str(statsfile),'x_column':'X','y_column':'Y','method':method}));assert r['n_pairs']==5 and math.isclose(r['correlation'],1,abs_tol=1e-12),r
    await rejected(c,'mean_confidence_interval',{'path':str(wide),'column_name':'编号'})
    await rejected(c,'correlate_columns',{'path':str(statsfile),'x_column':'X','y_column':'Y','method':'made-up'})
    print('STATISTICS PASS: known t CI and paired t/p, independent exclusion counts, Welch, Mann-Whitney, Pearson/Spearman and ID rejection',flush=True)

async def charts(c):
    for kind,x,y,fmt in [('bar','部门','一月','png'),('line','编号','二月','svg'),('scatter','X','Y','png'),('histogram','A',None,'svg')]:
        source=statsfile if kind in {'scatter','histogram'} else wide
        args={'path':str(source),'output':str(OUT/(kind+'.'+fmt)),'kind':kind,'x_column':x,'title':'销售数据与统计图'}
        if y:args['y_column']=y
        if kind=='bar':args['aggregation']='sum'
        r=payload(await c.call_tool('export_data_chart',args));p=pathlib.Path(r['path']);assert p.stat().st_size>1000,r
        assert not any('missing from font' in w for w in r['warnings']),r
        if fmt=='png':assert p.read_bytes().startswith(b'\x89PNG\r\n\x1a\n')
        else:assert ET.fromstring(p.read_bytes()).tag.endswith('svg')
    await rejected(c,'export_data_chart',{'path':str(wide),'output':str(OUT/'bar.png'),'kind':'bar','x_column':'部门','y_column':'一月'})
    print('CHARTS PASS: real Chinese bar/line/scatter/histogram exports, PNG/SVG signatures, no missing-font warning, overwrite rejection',flush=True)

audit=OUT/'公式核查.xlsx';book=Workbook();book.active.title='Sales Data';book.active.append(['value','formula']);book.active.append([10,'=SUM(A2:A3)']);book.active.append([20,"='Missing Sheet'!A1"]);book.save(audit);book.close()
cached=OUT/'缓存错误.xlsx'
with zipfile.ZipFile(audit) as zin,zipfile.ZipFile(cached,'w',zipfile.ZIP_DEFLATED) as zout:
    for member in zin.infolist():
        raw=zin.read(member.filename)
        if member.filename=='xl/worksheets/sheet1.xml':
            root=ET.fromstring(raw);n='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}';cell=next(c for c in root.findall('.//'+n+'c') if c.get('r')=='B2');cell.set('t','e');cell.find(n+'v').text='#DIV/0!';raw=ET.tostring(root)
        zout.writestr(member,raw)
source_hashes.update({p:hashlib.sha256(p.read_bytes()).hexdigest() for p in (audit,cached)})

async def excel_audit(c):
    r=payload(await c.call_tool('inspect_xlsx_structure',{'path':str(audit)}));assert r['sheets'][0]['formula_cells']==2 and r['sheets'][0]['formula_cells_without_cached_value']==2,r
    r=payload(await c.call_tool('audit_xlsx_formulas',{'path':str(audit)}));assert r['sheets_checked']==['Sales Data'] and any(f.get('missing_sheet')=='Missing Sheet' for f in r['findings']),r
    r=payload(await c.call_tool('audit_xlsx_formulas',{'path':str(cached)}));assert any(f.get('error')=='#DIV/0!' or f.get('error_value')=='#DIV/0!' or '#DIV/0!' in str(f) for f in r['findings']),r
    await rejected(c,'audit_xlsx_formulas',{'path':str(audit),'sheet':'不存在'})
    print('XLSX AUDIT PASS: root-absolute OOXML targets, formula/cache counts, broken sheet, cached error, invalid-sheet rejection',flush=True)

async def restricted(c):
    await rejected(c,'melt_local_table',{'path':str(wide),'output':str(OUT.parent/'forbidden.xlsx'),'id_columns':['编号'],'value_columns':['一月']})
    print('ALLOWED ROOT PASS: out-of-root output rejected',flush=True)

for name in EXPECTED:
    p=plugin_path(name)
    manifest=json.loads((p/'.codex-plugin/plugin.json').read_text(encoding='utf-8-sig'));assert manifest['name']==name and manifest['skills']=='./skills/'
    if (p/'local-source-hashes.json').exists():
        source=json.loads((p/'local-source-hashes.json').read_text(encoding='utf-8'))
        for entry in source['files']:assert hashlib.sha256((p/'source-archive'/source['source']/entry['path']).read_bytes()).hexdigest()==entry['sha256']
    assert set(d.name for d in (p/'skills').iterdir() if d.is_dir())==set(EXPECTED[name])
print('PACKAGING PASS: five Codex manifests, six skills and exact user-source archive hashes',flush=True)

async def main():
    for name,fn in [('dataframe-workbench',reshape),('statistics-workbench',stats),('data-visualization',charts),('xlsx-structure',excel_audit)]:await session(name,fn)
    await session('dataframe-workbench',restricted,OUT)
asyncio.run(main())
assert all(hashlib.sha256(p.read_bytes()).hexdigest()==digest for p,digest in source_hashes.items())
print('INPUT PRESERVATION PASS: all original input bytes unchanged',flush=True)

if not (ROOT/'.agents/plugins/marketplace.json').exists():
    cli=shutil.which('codex.cmd') or shutil.which('codex');assert cli
    stderr=(OUT/'app-server.stderr').open('w',encoding='utf-8')
    proc=subprocess.Popen([cli,'app-server'],env=dict(os.environ,CODEX_HOME=str(ROOT)),stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=stderr,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    mailbox=queue.Queue()
    def reader():
        for line in proc.stdout:
            try:mailbox.put(json.loads(line))
            except json.JSONDecodeError:pass
    threading.Thread(target=reader,daemon=True).start()
    def rpc(request):
        proc.stdin.write(json.dumps(request)+'\n');proc.stdin.flush()
        while True:
            response=mailbox.get(timeout=45)
            if response.get('id')==request['id']:assert 'error' not in response,response;return response['result']
    try:
        rpc({'id':1,'method':'initialize','params':{'clientInfo':{'name':'data-market-verification','version':'1.0.0'},'capabilities':{'experimentalApi':True}}})
        proc.stdin.write('{"method":"initialized","params":{}}\n');proc.stdin.flush()
        result=rpc({'id':2,'method':'skills/list','params':{'cwds':[str(OUT)],'forceReload':True}})
        (OUT/'skills-list.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        actual={s['name'] for entry in result['data'] for s in entry['skills'] if s['enabled']}
        expected={plugin+':'+skill for plugin,names in EXPECTED.items() for skill in names};assert expected<=actual,expected-actual
        assert not [error for entry in result['data'] for error in entry.get('errors',[])]
        print('CODEX DISCOVERY PASS: all six new namespaced skills enabled, no loader errors',flush=True)
    finally:
        proc.stdin.close()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
        stderr.close()
print('ALL DATA CATEGORY CHECKS PASSED',flush=True)

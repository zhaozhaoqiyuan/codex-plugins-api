"""Validate selected real Codex packages, archives and installed discovery without model API calls."""
import ast,hashlib,json,os,pathlib,queue,re,shutil,subprocess,sys,threading,zipfile
ROOT=pathlib.Path(sys.argv[1]).resolve();OUT=pathlib.Path(sys.argv[2]).resolve();OUT.mkdir(parents=True,exist_ok=False)
NAMES=sys.argv[3].split(',')
def plugin_path(name):
    catalog=ROOT/'.agents/plugins/marketplace.json'
    if catalog.exists():
        data=json.loads(catalog.read_text(encoding='utf-8-sig'))
        return ROOT/next(p['source']['path'] for p in data['plugins'] if p['name']==name)
    candidates=list((ROOT/'plugins/cache/codex-plugins-api'/name).glob('*/.codex-plugin/plugin.json'))
    return max(candidates,key=lambda p:tuple(map(int,p.parent.parent.name.split('.')))).parent.parent
expected=set();archive_count=0
for name in NAMES:
    p=plugin_path(name);manifest=json.loads((p/'.codex-plugin/plugin.json').read_text(encoding='utf-8-sig'))
    assert manifest['name']==name and manifest['skills']=='./skills/' and re.fullmatch(r'\d+\.\d+\.\d+',manifest['version'])
    for source in (p/'scripts').rglob('*.py'):
        if 'source-archive' not in source.parts:ast.parse(source.read_text(encoding='utf-8-sig'))
    if 'mcpServers' in manifest:
        mcp=json.loads((p/manifest['mcpServers']).read_text(encoding='utf-8-sig'));assert name in mcp['mcpServers']
    check=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(p/'scripts/run.ps1'),'--check'],capture_output=True,text=True,encoding='utf-8',timeout=1200)
    assert check.returncode==0,(name,check.stdout,check.stderr)
    assert json.loads(check.stdout)['ok']
    for folder in (p/'skills').iterdir():
        if not folder.is_dir():continue
        text=(folder/'SKILL.md').read_text(encoding='utf-8-sig');assert 'name: '+folder.name in text
        ui=(folder/'agents/openai.yaml').read_text(encoding='utf-8-sig');assert '$'+name+':'+folder.name in ui
        expected.add(name+':'+folder.name)
    if (p/'local-source-hashes.json').exists():
        source=json.loads((p/'local-source-hashes.json').read_text(encoding='utf-8-sig'))
        groups=source.get('sources',[source])
        for group in groups:
            z=zipfile.ZipFile(p/'source-archive'/group['archive']) if group.get('archive') else None
            try:
                for item in group['files']:
                    relative=group['source']+'/'+item['path']
                    data=z.read(relative) if z else (p/'source-archive'/relative).read_bytes()
                    assert hashlib.sha256(data).hexdigest()==item['sha256'],(name,item['path']);archive_count+=1
            finally:
                if z:z.close()
    print('PACKAGE PASS:',name,flush=True)
print('ARCHIVES VERIFIED:',archive_count,'original files;',len(expected),'active skills',flush=True)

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
        rpc({'id':1,'method':'initialize','params':{'clientInfo':{'name':'market-verification','version':'1.0.0'},'capabilities':{'experimentalApi':True}}})
        proc.stdin.write('{"method":"initialized","params":{}}\n');proc.stdin.flush()
        result=rpc({'id':2,'method':'skills/list','params':{'cwds':[str(OUT)],'forceReload':True}})
        (OUT/'skills-list.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        actual={s['name'] for e in result['data'] for s in e['skills'] if s['enabled'] and s.get('pluginId')}
        assert expected<=actual,expected-actual
        assert not [err for e in result['data'] for err in e.get('errors',[])]
        print('CODEX DISCOVERY PASS:',len(actual),'enabled plugin skills; no loader errors',flush=True)
    finally:
        proc.stdin.close()
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:proc.kill();proc.wait()
        stderr.close()
print('ALL SELECTED PACKAGE CHECKS PASSED',flush=True)

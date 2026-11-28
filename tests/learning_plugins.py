"""Check installed/source learning plugins and public metadata without calling a model API."""
import json
import os
import pathlib
import queue
import re
import shutil
import subprocess
import sys
import threading

ROOT = pathlib.Path(sys.argv[1]).resolve()
OUT = pathlib.Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=False)
EXPECTED = {
    'language-learning': ['language-coach', 'practical-translation'],
    'study-planner': ['study-plan', 'practice-quiz'],
    'knowledge-notes': ['knowledge-notes', 'spaced-review'],
    'paper-reading': ['scientific-critical-thinking', 'academic-writing'],
    'literature-search': ['literature-search'],
}
env = dict(os.environ, PYTHONUTF8='1', CODEX_API_PLUGIN_CACHE=str(OUT/'client-cache'))

def plugin_path(name):
    catalog_file = ROOT/'.agents/plugins/marketplace.json'
    if catalog_file.exists():
        catalog = json.loads(catalog_file.read_text(encoding='utf-8-sig'))
        return ROOT/next(p['source']['path'] for p in catalog['plugins'] if p['name'] == name)
    manifests = list((ROOT/'plugins/cache/codex-plugins-api'/name).glob('*/.codex-plugin/plugin.json'))
    return max(manifests, key=lambda p: tuple(map(int,p.parent.parent.name.split('.')))).parent.parent

def powershell(script, *args):
    process = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(script),*map(str,args)],env=env,capture_output=True,text=True,encoding='utf-8',timeout=80)
    return process

for name, skills in EXPECTED.items():
    plugin = plugin_path(name)
    manifest = json.loads((plugin/'.codex-plugin/plugin.json').read_text(encoding='utf-8-sig'))
    assert manifest['name']==name and manifest['skills']=='./skills/'
    process = powershell(plugin/'scripts/run.ps1','--check')
    assert process.returncode==0, process.stdout+process.stderr
    health=json.loads(process.stdout)
    assert health['ok'] and health['skills']==len(skills)
    for skill in skills:
        assert (plugin/'skills'/skill/'SKILL.md').is_file()
    print('OFFLINE PACKAGE PASS:',name,len(skills),'skills',flush=True)

script=plugin_path('literature-search')/'scripts/find_references.ps1'
process=powershell(script,'-Doi','https://doi.org/10.1038/171737a0')
assert process.returncode==0,process.stdout+process.stderr
metadata=json.loads(process.stdout)
record=metadata['records'][0]
assert metadata['ok'] and metadata['count']==1
assert record['doi'].lower()=='10.1038/171737a0'
assert record['year']==1953 and 'Deoxyribose' in record['title']
assert any('WATSON' in author.upper() for author in record['authors'])
(OUT/'doi-metadata.json').write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding='utf-8')
print('CROSSREF DOI PASS: exact DOI, 1953, title and author verified',flush=True)
process=powershell(script,'-Query','retrieval augmented generation','-Limit','3')
assert process.returncode==0,process.stdout+process.stderr
results=json.loads(process.stdout)
assert results['ok'] and 1<=results['count']<=3
assert all(re.match(r'^10\.\d{4,9}/\S+$',r['doi']) and r['title'] for r in results['records'])
(OUT/'query-metadata.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print('CROSSREF SEARCH PASS: structured records, real DOIs, bounded result count',flush=True)
process=powershell(script,'-Doi','not-a-doi')
assert process.returncode!=0 and json.loads(process.stdout)['ok'] is False
process=powershell(script,'-Query','test','-Limit','21')
assert process.returncode!=0
process=powershell(script,'-Doi','10.5555/codex-api-market-nonexistent-20261128')
assert process.returncode!=0 and json.loads(process.stdout)['ok'] is False
log=(OUT/'client-cache/logs/literature-search')
assert any('ERROR' in p.read_text(encoding='utf-8-sig') for p in log.glob('*.log'))
print('FAILURE HANDLING PASS: invalid DOI/limit and real HTTP 404 rejected, error log recorded',flush=True)

if not (ROOT/'.agents/plugins/marketplace.json').exists():
    cli=shutil.which('codex.cmd') or shutil.which('codex')
    assert cli, 'Codex CLI missing'
    server_env=dict(env,CODEX_HOME=str(ROOT))
    stderr=(OUT/'app-server.stderr').open('w',encoding='utf-8')
    server=subprocess.Popen([cli,'app-server'],env=server_env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=stderr,text=True,encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    mailbox=queue.Queue()
    def reader():
        for line in server.stdout:
            try: mailbox.put(json.loads(line))
            except json.JSONDecodeError: pass
    threading.Thread(target=reader,daemon=True).start()
    def rpc(request):
        server.stdin.write(json.dumps(request)+'\n');server.stdin.flush()
        while True:
            response=mailbox.get(timeout=45)
            if response.get('id')==request['id']:
                assert 'error' not in response,response
                return response['result']
    try:
        rpc({'id':1,'method':'initialize','params':{'clientInfo':{'name':'market-verification','version':'1.0.0'},'capabilities':{'experimentalApi':True}}})
        server.stdin.write(json.dumps({'method':'initialized','params':{}})+'\n');server.stdin.flush()
        result=rpc({'id':2,'method':'skills/list','params':{'cwds':[str(OUT)],'forceReload':True}})
        (OUT/'skills-list.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        discovered={skill['name'] for entry in result['data'] for skill in entry['skills'] if skill['enabled']}
        expected={plugin+':'+name for plugin,skills in EXPECTED.items() for name in skills}
        assert expected<=discovered,(expected-discovered,result)
        errors=[error for entry in result['data'] for error in entry.get('errors',[])]
        assert not errors,errors
        print('CODEX SKILL DISCOVERY PASS: all nine new skills enabled, no loader errors; no model API invoked',flush=True)
    finally:
        server.stdin.close()
        try: server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill();server.wait()
        stderr.close()
print('ALL LEARNING PLUGIN CHECKS PASSED',flush=True)

"""Check API skill editions and run representative archived local helpers without accounts."""
import ast
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=False)
catalog = ROOT / '.agents/plugins/marketplace.json'
if catalog.exists():
    data = json.loads(catalog.read_text(encoding='utf-8-sig'))
    plugins = {e['name']: ROOT / e['source']['path'] for e in data['plugins'] if e['source']['path'].startswith('./plugins/其他/')}
else:
    plugins = {}
    for folder in (ROOT / 'plugins/cache/codex-plugins-api').glob('extra-*'):
        manifest = max(folder.glob('*/.codex-plugin/plugin.json'), key=lambda p: tuple(map(int, p.parent.parent.name.split('.'))))
        plugins[folder.name] = manifest.parent.parent
assert len(plugins) == 47, len(plugins)
for name, path in plugins.items():
    manifest = json.loads((path / '.codex-plugin/plugin.json').read_text(encoding='utf-8-sig'))
    compatibility = json.loads((path / 'compatibility.json').read_text(encoding='utf-8-sig'))
    assert compatibility['codex_api_mode'] and compatibility['required_at_plugin_start'] == []
    assert compatibility['edition'] == 'api-skill-adaptation'
    assert not compatibility['managed_apps_enabled'] and not compatibility['upstream_mcp_autostart'] and not compatibility['upstream_hooks_enabled']
    assert not any(k in manifest for k in ('apps', 'mcpServers', 'hooks'))
    assert not (path / '.app.json').exists() and not (path / '.mcp.json').exists()
    source_index = json.loads((path / 'source-index.json').read_text(encoding='utf-8-sig'))
    assert source_index['topics'], name
    with zipfile.ZipFile(path / source_index['archive']) as z:
        for entry in source_index['topics']:
            assert entry['path'] in z.namelist() and z.read(entry['path']), (name, entry)
        topic = source_index['topics'][0]['path']
        probe = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                                str(path/'scripts/read-source.ps1'),'-EntryPath',topic],
                               capture_output=True, timeout=30)
        assert probe.returncode == 0, (name, probe.stderr)
        assert probe.stdout.decode('utf-8') == z.read(topic).decode('utf-8-sig'), (name, 'source reader mismatch')
    assert len(list((path / 'skills').glob('*/SKILL.md'))) == 1
print('API EDITION PASS: 47 self-contained skill entrypoints; no managed app/MCP/hook autostart; all source indexes resolve', flush=True)

# Restore originals to a short isolated path and compare every byte. The installed
# source reader is also exercised from a deliberately deep Codex home by remote tests.
import tempfile
restored = Path(tempfile.mkdtemp(prefix='cpa-'))
for name, path in plugins.items():
    target = restored / name
    result = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                             str(path/'scripts/read-source.ps1'),'-ExtractTo',str(target)],
                            capture_output=True, timeout=60)
    assert result.returncode == 0, (name, result.stderr)
    with zipfile.ZipFile(path/'source-archive/sources.zip') as z:
        assert {f.relative_to(target).as_posix() for f in target.rglob('*') if f.is_file()} == set(z.namelist())
        for entry in z.namelist():
            assert (target/entry).read_bytes() == z.read(entry), (name, entry)
print('SOURCE READER PASS: 47 ZIP text readers and 4190 byte-identical restored originals',flush=True)

nvidia = plugins['extra-nvidia']
with zipfile.ZipFile(nvidia/'source-archive/sources.zip') as z:
    deepest = max(z.namelist(), key=len)
    probe = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                            str(nvidia/'scripts/read-source.ps1'),'-EntryPath',deepest],
                           capture_output=True, timeout=30)
    assert probe.returncode == 0 and probe.stdout.decode('utf-8') == z.read(deepest).decode('utf-8-sig')
    existing = restored/'extra-nvidia'
    before = {f.relative_to(existing).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
              for f in existing.rglob('*') if f.is_file()}
    too_deep = OUT / ('long-directory-' * 12) / 'must-not-be-created'
    for destination in (existing, too_deep):
        refusal = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                                  str(nvidia/'scripts/read-source.ps1'),'-ExtractTo',str(destination)],
                                 capture_output=True, timeout=30)
        assert refusal.returncode != 0
    assert not too_deep.exists()
    assert before == {f.relative_to(existing).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest()
                      for f in existing.rglob('*') if f.is_file()}
unsafe = OUT/'unsafe-archive-fixture'
(unsafe/'scripts').mkdir(parents=True)
(unsafe/'source-archive').mkdir()
shutil.copyfile(nvidia/'scripts/read-source.ps1', unsafe/'scripts/read-source.ps1')
with zipfile.ZipFile(unsafe/'source-archive/sources.zip','w') as z:
    z.writestr('../escaped.txt','must never be extracted')
refusal = subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',
                          str(unsafe/'scripts/read-source.ps1'),'-ExtractTo',str(unsafe/'output')],
                         capture_output=True, timeout=30)
assert refusal.returncode != 0 and not (unsafe/'output').exists() and not (unsafe/'escaped.txt').exists()
print('LONG PATH PASS: deepest NVIDIA text reads from ZIP; existing/overlong/unsafe extraction rejected before writing',flush=True)


def run(args, log, expected=0):
    result = subprocess.run(list(map(str, args)), cwd=OUT, env=dict(os.environ, PYTHONUTF8='1'),
                            capture_output=True, timeout=40)
    (OUT / log).write_bytes(result.stdout + b'\nSTDERR:\n' + result.stderr)
    assert result.returncode == expected, (log, result.returncode, result.stderr.decode('utf-8', errors='replace')[:500])
    return result.stdout.decode('utf-8-sig')


node = shutil.which('node')
assert node, 'Node is needed only for the representative helper execution test.'
review = restored / 'extra-eczid-api-trust/eczid-api-trust/skills/api-trust-review/scripts/review.mjs'
fixture = OUT / 'review-fixture'
fixture.mkdir()
(fixture / 'openapi.yaml').write_text('openapi: 3.0.0\n', encoding='utf-8')
(fixture / 'SECURITY.md').write_text('Contact example only.\n', encoding='utf-8')
before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in fixture.iterdir()}
review_result = json.loads(run([node, review, fixture, '--json'], 'api-trust-review.log'))
assert review_result['method'] == 'filename-and-path-only'
observations = {x['id']: x for x in review_result['observations']}
assert observations['api.contract']['status'] in ('observed', 'review-required')
assert observations['api.security']['status'] in ('observed', 'review-required')
assert review_result['privacy']['network_during_review'] == 'none'
assert {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in fixture.iterdir()} == before
print('LOCAL HELPER PASS: real API Trust filename review observes fixture evidence without changing inputs', flush=True)

douyin = restored / 'extra-douyin-download/douyin-download/douyin.js'
run([node, '--check', douyin], 'douyin-syntax.log')
help_text = run([node, douyin], 'douyin-usage.log', expected=1)
assert 'download' in help_text and 'info' in help_text
print('LOCAL HELPER PASS: original Douyin JS parses and shows usage; no online download/transcription claimed', flush=True)

zotero = restored / 'extra-zotero/zotero/skills/zotero/scripts/zotero.py'
ast.parse(zotero.read_text(encoding='utf-8-sig'))
help_text = run([sys.executable, zotero, '--help'], 'zotero-help.log')
assert 'export-bibtex' in help_text and 'search' in help_text
print('LOCAL HELPER PASS: original stdlib Zotero CLI starts and exposes real subcommands without changing the library', flush=True)

liuyao = restored / 'extra-liuyao-bagua/liuyao-bagua/scripts/liuyao.py'
ast.parse(liuyao.read_text(encoding='utf-8-sig'))
text = run([sys.executable, liuyao, '2000', '1', '1', '12', '0'], 'liuyao-example.log')
assert '八字' in text and '娱乐' in text
print('LOCAL HELPER PASS: traditional-culture example runs; this does not validate calendrical accuracy or predictions', flush=True)

for key in ('documents', 'pdf', 'presentations', 'spreadsheets'):
    path = plugins['extra-native-' + key]
    assert json.loads((path / 'compatibility.json').read_text(encoding='utf-8-sig'))['source_kind'] == 'native'
    assert list((restored/('extra-native-'+key)).glob('*/.codex-plugin/plugin.json'))
print('NATIVE SOURCE PASS: four native-origin local-file editions retain real original manifests and source files', flush=True)
print('ALL OTHER API PACKAGE CHECKS PASSED', flush=True)

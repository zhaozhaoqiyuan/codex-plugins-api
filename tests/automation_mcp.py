"""Real MCP functional checks, persistent notes, and bounded GitHub HTTP error cases."""
import asyncio
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import sys
from urllib.error import HTTPError
from unittest.mock import patch
import uuid

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
OUT.mkdir(parents=True, exist_ok=False)
IDS = ['github-projects', 'local-file-workflows', 'work-notes']


def plugin(name):
    if (ROOT / '.agents/plugins/marketplace.json').exists():
        catalog = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text(encoding='utf-8-sig'))
        return ROOT / next(p['source']['path'] for p in catalog['plugins'] if p['name'] == name)
    return max((ROOT / 'plugins/cache/codex-plugins-api' / name).glob('*/.codex-plugin/plugin.json'),
               key=lambda p: tuple(map(int, p.parent.parent.name.split('.')))).parent.parent


def params(name, **extra):
    env = dict(os.environ, PYTHONUTF8='1', **extra)
    env.pop('GH_TOKEN', None)
    env.pop('CODEX_GITHUB_TOKEN', None)
    return StdioServerParameters(command='powershell.exe',
                                args=['-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                                      '-File', str(plugin(name) / 'scripts/run.ps1')],
                                cwd=str(plugin(name)), env=env)


async def call(client, name, args, reject=False):
    result = await client.call_tool(name, args)
    if reject:
        assert result.isError, (name, result)
        return result
    assert not result.isError, (name, result.content)
    data = result.structuredContent or json.loads(result.content[0].text)
    return data.get('result', data)


async def file_checks():
    base = OUT / 'files'
    base.mkdir()
    target = base / 'copies'
    target.mkdir()
    a = base / 'file2.txt'
    b = base / 'file10.txt'
    a.write_text('中文原文件\n', encoding='utf-8')
    b.write_bytes(a.read_bytes())
    hashes = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in (a, b)}
    other = base / 'other'
    other.mkdir()
    (other / a.name).write_text('different', encoding='utf-8')
    async with stdio_client(params('local-file-workflows', CODEX_API_ALLOWED_ROOT=str(base))) as (r, w):
        async with ClientSession(r, w) as c:
            await c.initialize()
            assert len((await c.list_tools()).tools) == 3
            listing = await call(c, 'inspect_local_folder', {'path': str(base), 'pattern': '*.txt'})
            assert [e['name'] for e in listing['entries']] == ['file2.txt', 'file10.txt'], listing
            duplicates = await call(c, 'find_duplicate_files', {'paths': [str(a), str(b)]})
            assert len(duplicates['duplicate_groups']) == 1 and duplicates['duplicate_groups'][0]['sha256'] == hashes[a]
            await call(c, 'copy_files_to_folder', {'paths': [str(a), str(other / a.name)], 'target_folder': str(target)}, reject=True)
            assert not list(target.iterdir())
            copied = await call(c, 'copy_files_to_folder', {'paths': [str(a), str(b)], 'target_folder': str(target)})
            assert copied['ok'] and len(copied['results']) == 2
            for original, sha in hashes.items():
                assert hashlib.sha256(original.read_bytes()).hexdigest() == sha
                assert hashlib.sha256((target / original.name).read_bytes()).hexdigest() == sha
            await call(c, 'copy_files_to_folder', {'paths': [str(a)], 'target_folder': str(target)}, reject=True)
            await call(c, 'inspect_local_folder', {'path': str(OUT)}, reject=True)
            await call(c, 'inspect_local_folder', {'path': 'https://example.com'}, reject=True)
            await call(c, 'find_duplicate_files', {'paths': [str(a), str(a)]}, reject=True)
            await call(c, 'inspect_local_folder', {'path': str(base), 'limit': 501}, reject=True)
    print('FILES MCP PASS: natural sort, exact duplicates, verified copies, unchanged source, collision/overwrite/allowedRoot rejection', flush=True)


async def note_checks():
    store = OUT / 'persistent-notes'
    saved = []
    async with stdio_client(params('work-notes', CODEX_WORK_NOTES_DIR=str(store))) as (r, w):
        async with ClientSession(r, w) as c:
            await c.initialize()
            assert len((await c.list_tools()).tools) == 3
            for _ in range(2):
                saved.append(await call(c, 'save_work_note', {'title': '复盘记录', 'text': '季度检查 alpha 中文', 'tags': ['工作']}))
            assert saved[0]['id'] != saved[1]['id']
            for item in saved:
                assert Path(item['path']).parent == store
                uuid.UUID(item['id'])
            first_hash = hashlib.sha256(Path(saved[0]['path']).read_bytes()).hexdigest()
            found = await call(c, 'search_work_notes', {'query': 'ALPHA 中文'})
            assert len(found['matches']) == 2 and found['search_type'] == 'casefold-keywords'
            await call(c, 'read_work_note', {'note_id': '../config'}, reject=True)
            await call(c, 'save_work_note', {'title': 'x', 'text': 'a' * 8001}, reject=True)
            (store / (str(uuid.uuid4()) + '.json')).write_text('{bad-json', encoding='utf-8')
            found = await call(c, 'search_work_notes', {'query': '季度'})
            assert found['invalid_entries'] == 1 and len(found['matches']) == 2
    # Actual launcher restart must retain the same independent note files.
    async with stdio_client(params('work-notes', CODEX_WORK_NOTES_DIR=str(store))) as (r, w):
        async with ClientSession(r, w) as c:
            await c.initialize()
            note = await call(c, 'read_work_note', {'note_id': saved[0]['id']})
            assert note['text'] == '季度检查 alpha 中文'
            assert hashlib.sha256(Path(saved[0]['path']).read_bytes()).hexdigest() == first_hash
    assert not (plugin('work-notes') / 'data').exists()
    print('NOTES MCP PASS: immutable UUIDs, Chinese/casefold search, read, invalid input/corrupt entry handling, persistence after process restart', flush=True)


async def github_checks():
    async with stdio_client(params('github-projects')) as (r, w):
        async with ClientSession(r, w) as c:
            await c.initialize()
            assert len((await c.list_tools()).tools) == 3
            results = await call(c, 'search_github_projects', {'query': 'repo:openai/codex', 'limit': 2})
            assert any(x['full_name'] == 'openai/codex' for x in results['repositories']), results
            contents = await call(c, 'read_github_text_file', {'owner': 'openai', 'repo': 'codex', 'path': 'README.md'})
            assert 'codex' in contents['text'].casefold() and contents['bytes'] > 100
            issues = await call(c, 'list_github_issues', {'owner': 'openai', 'repo': 'codex', 'limit': 5})
            assert 'issues' in issues and len(issues['issues']) <= 5
            for tool, args in [
                ('list_github_issues', {'owner': '../bad', 'repo': 'codex'}),
                ('read_github_text_file', {'owner': 'openai', 'repo': 'codex', 'path': '../config'}),
                ('search_github_projects', {'query': 'codex', 'limit': 11}),
            ]:
                await call(c, tool, args, reject=True)
    print('GITHUB MCP PASS: anonymous live repository search, UTF-8 contents and issue reads; invalid owner/path/limits rejected', flush=True)


def github_error_checks():
    spec = importlib.util.spec_from_file_location('github_test_server', plugin('github-projects') / 'scripts/server.py')
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    class Fake:
        def __init__(self, status, headers):
            self.count = 0
            self.status = status
            self.headers = headers
        def open(self, *args, **kwargs):
            self.count += 1
            raise HTTPError('https://api.github.com/fake', self.status, 'fixture', self.headers, io.BytesIO(b'not logged'))
    for status, headers, expected in [(401, {}, 1), (403, {'X-RateLimit-Remaining': '0'}, 1),
                                      (429, {'Retry-After': '3600'}, 1), (503, {}, 3)]:
        opener = Fake(status, headers)
        with patch.object(module.request, 'build_opener', return_value=opener), patch.object(module.time, 'sleep'):
            try:
                module.get_json('/repos/openai/codex', operation='error-test')
                raise AssertionError('Expected controlled GitHub failure')
            except ValueError as exc:
                assert f'HTTP {status}' in str(exc)
        assert opener.count == expected, (status, opener.count)
    try:
        module.FixedHostRedirect().redirect_request(None, None, 302, '', {}, 'https://evil.invalid/')
        raise AssertionError('Cross-host redirect accepted')
    except ValueError:
        pass
    print('GITHUB ERROR PASS: 401/403 explicit, long Retry-After rejected, 503 capped at three attempts, credential redirect blocked', flush=True)


async def main():
    await file_checks()
    await note_checks()
    await github_checks()


github_error_checks()
asyncio.run(main())

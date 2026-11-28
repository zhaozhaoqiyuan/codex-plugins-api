"""Verify every archived original against JSON or legacy Markdown SHA256 records."""
import hashlib
import json
from pathlib import Path
import re
import sys
import zipfile

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
catalog = ROOT / '.agents/plugins/marketplace.json'
if catalog.exists():
    data = json.loads(catalog.read_text(encoding='utf-8-sig'))
    plugins = [(entry['name'], ROOT / entry['source']['path']) for entry in data['plugins']]
else:
    plugins = []
    for directory in (ROOT / 'plugins/cache/codex-plugins-api').iterdir():
        if directory.is_dir():
            manifest = max(directory.glob('*/.codex-plugin/plugin.json'),
                           key=lambda p: tuple(map(int, p.parent.parent.name.split('.'))))
            plugins.append((directory.name, manifest.parent.parent))
total = 0
packages = {}
for name, plugin in plugins:
    archive = plugin / 'source-archive'
    if not archive.exists():
        continue
    index = plugin / 'local-source-hashes.json'
    expected = {}
    zip_paths = {}
    if index.exists():
        data = json.loads(index.read_text(encoding='utf-8-sig'))
        for group in data.get('sources', [data]):
            if group.get('archive'):
                zip_paths[group['source']] = group['archive']
            for item in group['files']:
                expected[(Path(group['source']) / item['path']).as_posix()] = item['sha256']
    else:
        text = (plugin / 'LOCAL-SOURCES.md').read_text(encoding='utf-8-sig')
        source = re.search(r'来源标识：`([^`]+)`', text).group(1)
        expected = {(Path(source) / path).as_posix(): sha for path, sha in
                    re.findall(r'\| `([^`]+)` \| `([a-f0-9]{64})` \|', text)}
    containers = set(zip_paths.values())
    actual = {p.relative_to(archive).as_posix() for p in archive.rglob('*') if p.is_file()
              and p.relative_to(archive).as_posix() not in containers}
    zipped = {}
    for container in containers:
        with zipfile.ZipFile(archive / container) as z:
            assert len(z.namelist()) == len(set(z.namelist())), (name, 'duplicate ZIP entries')
            assert z.testzip() is None
            for entry in z.namelist():
                assert entry not in zipped and entry not in actual, (name, 'duplicate original', entry)
                assert zip_paths.get(entry.split('/')[0]) == container, (name, 'unindexed archive source', entry)
                zipped[entry] = hashlib.sha256(z.read(entry)).hexdigest()
    actual.update(zipped)
    assert actual == set(expected), (name, 'Unrecorded or missing archive files', actual ^ set(expected))
    for relative, sha in expected.items():
        digest = zipped[relative] if relative in zipped else hashlib.sha256((archive / relative).read_bytes()).hexdigest()
        assert digest == sha, (name, relative)
    packages[name] = len(expected)
    total += len(expected)
result = {'verified_original_files': total, 'packages_with_originals': len(packages), 'package_counts': packages}
OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
print('ARCHIVE AUDIT PASS:', total, 'original files;', len(packages), 'packages; no missing/unrecorded files or hash mismatches')

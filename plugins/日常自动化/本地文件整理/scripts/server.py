"""Non-destructive local folder inspection, duplicate detection and verified copies."""
import argparse
import fnmatch
import hashlib
import json
import logging
import os
from pathlib import Path
import time

from natsort import natsorted
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations

server = FastMCP('local-file-workflows', log_level='ERROR')
READ = ToolAnnotations(readOnlyHint=True, destructiveHint=False, openWorldHint=False)
WRITE = ToolAnnotations(readOnlyHint=False, destructiveHint=False, openWorldHint=False)
MAX_FILE = 100 * 1024 * 1024
MAX_TOTAL = 500 * 1024 * 1024


def local_path(value, directory=False):
    if not value or '://' in value or value.startswith(('\\\\', '//')) or '\0' in value:
        raise ValueError('Use an absolute local path, not a URL or network share.')
    path = Path(value)
    if not path.is_absolute():
        raise ValueError('Use an absolute local path.')
    path = path.resolve()
    if str(path).startswith(('\\\\', '//')) or ':' in str(path)[2:]:
        raise ValueError('Network shares and alternate data streams are unsupported.')
    allowed = os.environ.get('CODEX_API_ALLOWED_ROOT')
    if allowed and not path.is_relative_to(Path(allowed).resolve()):
        raise ValueError('Path is outside the configured allowedRoot.')
    if directory:
        if not path.is_dir():
            raise ValueError('Choose an existing local directory.')
    elif not path.is_file() or path.stat().st_size > MAX_FILE:
        raise ValueError('Choose an existing regular file no larger than 100 MiB.')
    return path


def selected_files(paths, limit):
    if not 1 <= len(paths) <= limit:
        raise ValueError(f'Select 1..{limit} files.')
    result = [local_path(value) for value in paths]
    if len(set(result)) != len(result):
        raise ValueError('The file selection contains duplicate paths.')
    if sum(p.stat().st_size for p in result) > MAX_TOTAL:
        raise ValueError('The selected files exceed 500 MiB total.')
    return result


def digest(path):
    size = 0
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            size += len(block)
            if size > MAX_FILE:
                raise ValueError('File grew beyond 100 MiB while reading.')
            h.update(block)
    return h.hexdigest(), size


@server.tool(annotations=READ)
def inspect_local_folder(path: str, pattern: str = '*', limit: int = 200) -> dict:
    """Naturally sort a bounded single directory listing; never recurse or change files."""
    folder = local_path(path, directory=True)
    if not 1 <= limit <= 500 or not pattern or len(pattern) > 200 or any(c in pattern for c in ('/', '\\', '\0')):
        raise ValueError('Use a basename glob and limit 1..500.')
    entries = []
    scanned = 0
    skipped = 0
    with os.scandir(folder) as iterator:
        for entry in iterator:
            scanned += 1
            if scanned > 5000:
                raise ValueError('Folder has more than 5000 entries; choose a smaller directory.')
            if not fnmatch.fnmatchcase(entry.name.casefold(), pattern.casefold()):
                continue
            try:
                resolved = Path(entry.path).resolve()
                allowed = os.environ.get('CODEX_API_ALLOWED_ROOT')
                if str(resolved).startswith(('\\\\', '//')) or (allowed and not resolved.is_relative_to(Path(allowed).resolve())):
                    skipped += 1
                    continue
                st = entry.stat()
                entries.append({'name': entry.name, 'path': str(folder / entry.name),
                                'type': 'directory' if entry.is_dir() else 'file',
                                'bytes': st.st_size, 'modified_unix': st.st_mtime})
            except OSError:
                skipped += 1
    ordered = natsorted(entries, key=lambda item: item['name'].casefold())
    return {'folder': str(folder), 'entries': ordered[:limit], 'matched': len(ordered),
            'scanned': scanned, 'truncated': len(ordered) > limit, 'skipped': skipped, 'recursive': False}


@server.tool(annotations=READ)
def find_duplicate_files(paths: list[str]) -> dict:
    """Group explicitly selected files with identical SHA256 bytes; no deletion."""
    files = selected_files(paths, 1000)
    groups = {}
    total = 0
    for path in files:
        sha, size = digest(path)
        total += size
        if total > MAX_TOTAL:
            raise ValueError('Files grew beyond the 500 MiB total limit.')
        groups.setdefault((sha, size), []).append(str(path))
    return {'files_checked': len(files), 'bytes_read': total,
            'duplicate_groups': [{'sha256': sha, 'bytes': size, 'paths': items}
                                 for (sha, size), items in groups.items() if len(items) > 1]}


@server.tool(annotations=WRITE)
def copy_files_to_folder(paths: list[str], target_folder: str) -> dict:
    """Copy explicit files to an existing folder using exclusive writes and SHA256 verification."""
    files = selected_files(paths, 200)
    target = local_path(target_folder, directory=True)
    names = [p.name.casefold() for p in files]
    if len(set(names)) != len(names):
        raise ValueError('Selected basenames collide; choose distinct names before copying.')
    targets = [target / p.name for p in files]
    if any(p.exists() or p.is_symlink() for p in targets):
        raise ValueError('A target already exists; no files were copied.')
    results = []
    total = 0
    for src, dest in zip(files, targets):
        created = False
        try:
            before = src.stat()
            expected, expected_size = digest(src)
            if total + expected_size > MAX_TOTAL:
                raise ValueError('Files grew beyond the total byte limit.')
            actual = hashlib.sha256()
            copied = 0
            with src.open('rb') as reader, dest.open('xb') as writer:
                created = True
                for block in iter(lambda: reader.read(1024 * 1024), b''):
                    copied += len(block)
                    if copied > MAX_FILE or total + copied > MAX_TOTAL:
                        raise ValueError('Input grew beyond copy limits.')
                    writer.write(block)
                    actual.update(block)
                writer.flush()
                os.fsync(writer.fileno())
            total += copied
            after = src.stat()
            verified, written_size = digest(dest)
            if (before.st_size, before.st_mtime_ns) != (after.st_size, after.st_mtime_ns) or actual.hexdigest() != expected or verified != expected or written_size != expected_size:
                raise ValueError('Source changed during copy or output hash verification failed.')
            results.append({'source': str(src), 'target': str(dest), 'status': 'copied', 'bytes': copied, 'sha256': verified})
        except (OSError, ValueError) as exc:
            # Preserve any partial output for diagnosis; never delete or overwrite user files.
            logging.getLogger(__name__).error('Copy failed for selected file: %s', type(exc).__name__)
            results.append({'source': str(src), 'target': str(dest), 'status': 'failed',
                            'error_type': type(exc).__name__, 'detail': str(exc), 'partial_target_may_exist': created})
            return {'ok': False, 'results': results, 'not_attempted': len(files) - len(results),
                    'warning': 'Completed copies remain. Inspect partial outputs before retrying with new names.'}
    return {'ok': True, 'results': results, 'bytes_copied': total}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--stdio', action='store_true')
    args = parser.parse_args()
    if args.check:
        print(json.dumps({'ok': True, 'plugin': 'local-file-workflows'}))
    else:
        server.run(transport='stdio')

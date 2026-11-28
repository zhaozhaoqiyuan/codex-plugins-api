"""Local file helpers shared by this plugin's tools."""
import io
import os
from pathlib import Path

MAX_BYTES = 100 * 1024 * 1024

def input_path(value, suffixes):
    if not value or "://" in value or value.startswith(("\\\\", "//")):
        raise ValueError("Use an absolute local path, not a URL or network share.")
    p = Path(value)
    if not p.is_absolute():
        raise ValueError("Use an absolute local path.")
    p = p.resolve()
    allowed = os.environ.get("CODEX_API_ALLOWED_ROOT")
    if allowed and not p.is_relative_to(Path(allowed).resolve()):
        raise ValueError("Path is outside the configured allowedRoot.")
    if str(p).startswith(("\\\\", "//")) or not p.is_file():
        raise ValueError("Input must be an existing local file.")
    if p.suffix.lower() not in suffixes:
        raise ValueError("Unsupported file format.")
    if p.stat().st_size > MAX_BYTES:
        raise ValueError("Input exceeds 100 MiB.")
    return p

def new_path(value, suffix):
    p = Path(value)
    if not p.is_absolute() or "://" in value or value.startswith(("\\\\", "//")):
        raise ValueError("Output must be an absolute local path.")
    p = p.resolve()
    allowed = os.environ.get("CODEX_API_ALLOWED_ROOT")
    if allowed and not p.is_relative_to(Path(allowed).resolve()):
        raise ValueError("Output is outside the configured allowedRoot.")
    if str(p).startswith(("\\\\", "//")):
        raise ValueError("Network shares are not supported.")
    if p.suffix.lower() != suffix or not p.parent.is_dir():
        raise ValueError("Check the output extension and existing parent directory.")
    if p.exists():
        raise ValueError("Output already exists; choose a new filename.")
    return p

def save_new(p, data):
    if len(data) > MAX_BYTES:
        raise ValueError("Output exceeds 100 MiB.")
    with p.open("xb") as f:
        f.write(data)
    return {"path": str(p), "bytes": len(data)}

def save_office(p, document):
    buf = io.BytesIO()
    document.save(buf)
    return save_new(p, buf.getvalue())

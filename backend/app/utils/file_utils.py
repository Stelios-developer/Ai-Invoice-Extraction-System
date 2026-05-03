"""File handling helpers: safe filenames, validation, persistence."""
from __future__ import annotations

import os
import re
import secrets
from pathlib import Path
from typing import Iterable, Optional

from app.core.config import settings
from app.core.exceptions import FileTooLargeError, UnsupportedFileError


_FILENAME_SAFE = re.compile(r"[^A-Za-z0-9._-]+")


def safe_filename(name: str) -> str:
    """Return a path-safe filename, preserving the extension."""
    name = os.path.basename(name or "upload")
    base, ext = os.path.splitext(name)
    base = _FILENAME_SAFE.sub("_", base).strip("._-") or "upload"
    ext = ext.lower()
    token = secrets.token_hex(4)
    return f"{base}_{token}{ext}"


def get_extension(filename: str) -> str:
    return os.path.splitext(filename or "")[1].lstrip(".").lower()


def validate_extension(filename: str, allowed: Optional[Iterable[str]] = None) -> str:
    ext = get_extension(filename)
    allowed_set = set(a.lower() for a in (allowed or settings.ALLOWED_EXTENSIONS))
    if ext not in allowed_set:
        raise UnsupportedFileError(
            f"Unsupported file type: '.{ext}'. Allowed: {sorted(allowed_set)}"
        )
    return ext


def validate_size(size_bytes: int) -> None:
    if size_bytes > settings.max_upload_bytes:
        raise FileTooLargeError(
            f"File too large ({size_bytes} bytes). Max {settings.MAX_UPLOAD_SIZE_MB} MB."
        )


def save_upload_bytes(content: bytes, filename: str) -> Path:
    """Persist uploaded content to disk under the configured uploads dir."""
    upload_dir = Path(settings.UPLOAD_DIR)
    upload_dir.mkdir(parents=True, exist_ok=True)
    path = upload_dir / safe_filename(filename)
    path.write_bytes(content)
    return path

"""app/utils/file_utils.py — File handling helpers."""
from __future__ import annotations
import hashlib
import os
import uuid
from pathlib import Path
from typing import Optional
from app.core.config import settings


def get_upload_path(user_id: str, filename: str) -> Path:
    """Return deterministic upload path: uploads/<user_id>/<uuid>_<filename>."""
    user_dir = settings.UPLOAD_DIR / str(user_id)
    user_dir.mkdir(parents=True, exist_ok=True)
    unique_name = f"{uuid.uuid4().hex}_{filename}"
    return user_dir / unique_name


def get_file_extension(filename: str) -> str:
    return Path(filename).suffix.lstrip(".").lower()


def is_allowed_extension(filename: str) -> bool:
    return get_file_extension(filename) in settings.allowed_extensions_set


def compute_file_hash(file_path: Path) -> str:
    """SHA-256 hash for deduplication detection."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def human_readable_size(size_bytes: int) -> str:
    for unit in ["B", "KB", "MB", "GB"]:
        if size_bytes < 1024:
            return f"{size_bytes:.1f} {unit}"
        size_bytes //= 1024
    return f"{size_bytes:.1f} TB"

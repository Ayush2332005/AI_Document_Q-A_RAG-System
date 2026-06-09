"""app/utils/validators.py — Reusable validation helpers."""
from __future__ import annotations
from fastapi import HTTPException, UploadFile, status
from app.core.config import settings


def validate_upload_file(file: UploadFile) -> None:
    """Raise HTTP 400/413 if the file type or size is unacceptable."""
    if not file.filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No filename provided.")

    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in settings.allowed_extensions_set:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File type '.{ext}' is not allowed. Supported: {', '.join(settings.ALLOWED_EXTENSIONS)}",
        )


async def validate_file_size(file: UploadFile) -> bytes:
    """Read file contents and enforce max size limit. Returns bytes."""
    contents = await file.read()
    if len(contents) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {settings.MAX_FILE_SIZE_MB} MB.",
        )
    await file.seek(0)
    return contents

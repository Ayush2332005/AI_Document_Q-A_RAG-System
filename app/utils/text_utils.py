"""app/utils/text_utils.py — Text cleaning and normalisation helpers."""
from __future__ import annotations
import re
import unicodedata


def clean_text(text: str) -> str:
    """Normalise unicode, collapse whitespace, remove control characters."""
    # Normalise unicode (NFC form)
    text = unicodedata.normalize("NFC", text)
    # Remove non-printable / control characters (keep newlines and tabs)
    text = re.sub(r"[^\x09\x0A\x0D\x20-\x7E\u00A0-\uFFFF]", " ", text)
    # Collapse multiple blank lines into two
    text = re.sub(r"\n{3,}", "\n\n", text)
    # Collapse multiple spaces
    text = re.sub(r"[ \t]{2,}", " ", text)
    return text.strip()


def split_into_chunks(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """
    Split text into overlapping character-based chunks.

    Tries to break on sentence boundaries ('. ', '! ', '? ') when possible
    to avoid cutting mid-sentence.
    """
    if not text:
        return []

    chunks: list[str] = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)

        # Try to break at a sentence boundary near the end
        if end < text_len:
            for sep in (". ", "! ", "? ", "\n\n", "\n"):
                boundary = text.rfind(sep, start + chunk_size // 2, end)
                if boundary != -1:
                    end = boundary + len(sep)
                    break

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        start = end - overlap if end - overlap > start else end

    return chunks


def truncate_text(text: str, max_chars: int = 300) -> str:
    """Return a truncated excerpt ending at a word boundary."""
    if len(text) <= max_chars:
        return text
    truncated = text[:max_chars]
    last_space = truncated.rfind(" ")
    return (truncated[:last_space] if last_space > 0 else truncated) + "…"

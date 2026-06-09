"""
app/services/text_processing.py
────────────────────────────────
Document text extraction pipeline.

Supports:
  • PDF  — via pdfplumber (preserves layout better than PyPDF2)
  • DOCX — via python-docx
  • TXT  — direct read with encoding detection

Returns a list of (page_number, text) tuples so downstream chunking
can attach accurate page citations to every chunk.
"""
from __future__ import annotations
import io
import logging
from pathlib import Path
from typing import List, Tuple

logger = logging.getLogger(__name__)

PagedText = List[Tuple[int, str]]  # [(page_number, text), ...]


def extract_text_from_pdf(file_path: Path) -> PagedText:
    """Extract text page-by-page from a PDF using pdfplumber."""
    try:
        import pdfplumber
    except ImportError:
        raise RuntimeError("pdfplumber is not installed. Run: pip install pdfplumber")

    pages: PagedText = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for i, page in enumerate(pdf.pages, start=1):
                text = page.extract_text() or ""
                if text.strip():
                    pages.append((i, text))
        logger.info("PDF extracted", extra={"path": str(file_path), "pages": len(pages)})
    except Exception as exc:
        logger.error("PDF extraction failed", extra={"error": str(exc)})
        raise
    return pages


def extract_text_from_docx(file_path: Path) -> PagedText:
    """Extract text from a DOCX file (no native page numbers → page=1)."""
    try:
        from docx import Document
    except ImportError:
        raise RuntimeError("python-docx is not installed. Run: pip install python-docx")

    try:
        doc = Document(str(file_path))
        paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
        full_text = "\n".join(paragraphs)
        logger.info("DOCX extracted", extra={"path": str(file_path), "paragraphs": len(paragraphs)})
        return [(1, full_text)] if full_text else []
    except Exception as exc:
        logger.error("DOCX extraction failed", extra={"error": str(exc)})
        raise


def extract_text_from_txt(file_path: Path) -> PagedText:
    """Read plain text, trying UTF-8 then latin-1 fallback."""
    for encoding in ("utf-8", "latin-1", "cp1252"):
        try:
            text = file_path.read_text(encoding=encoding)
            logger.info("TXT extracted", extra={"path": str(file_path), "encoding": encoding})
            return [(1, text)] if text.strip() else []
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Unable to decode file {file_path} with any supported encoding.")


def extract_text(file_path: Path, file_type: str) -> PagedText:
    """Dispatch to the correct extractor based on file_type."""
    extractors = {
        "pdf":  extract_text_from_pdf,
        "docx": extract_text_from_docx,
        "txt":  extract_text_from_txt,
    }
    extractor = extractors.get(file_type.lower())
    if not extractor:
        raise ValueError(f"Unsupported file type: {file_type}")
    return extractor(file_path)

"""tests/unit/test_text_processing.py — Unit tests for text utilities."""
import pytest
from app.utils.text_utils import clean_text, split_into_chunks, truncate_text


def test_clean_text_collapses_whitespace():
    result = clean_text("Hello   World\n\n\n\nEnd")
    assert "  " not in result
    assert result.count("\n") <= 2


def test_split_into_chunks_basic():
    text = "word " * 200  # 1000 chars
    chunks = split_into_chunks(text, chunk_size=200, overlap=20)
    assert len(chunks) > 1
    for c in chunks:
        assert len(c) <= 250  # allow slight overflow at boundaries


def test_split_into_chunks_overlap():
    text = "A" * 100 + " " + "B" * 100
    chunks = split_into_chunks(text, chunk_size=80, overlap=20)
    assert len(chunks) >= 2


def test_split_empty_text():
    assert split_into_chunks("") == []


def test_truncate_text_short():
    assert truncate_text("Hi", max_chars=100) == "Hi"


def test_truncate_text_long():
    text = "word " * 100
    result = truncate_text(text, max_chars=50)
    assert len(result) <= 55  # allow ellipsis
    assert result.endswith("…")

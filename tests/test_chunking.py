import pytest

from filings_assistant.chunking import chunk_text


def test_short_text_is_one_chunk():
    assert chunk_text("hello world") == ["hello world"]


def test_empty_text_gives_no_chunks():
    assert chunk_text("   \n ") == []


def test_long_text_is_split_with_overlap():
    text = " ".join(f"word{i}" for i in range(1000))  # about 6,900 characters
    chunks = chunk_text(text, size=2000, overlap=200)
    assert len(chunks) > 1
    assert all(len(c) <= 2000 for c in chunks)
    assert chunks[0][-50:] in text and chunks[1][:20] in chunks[0]  # consecutive chunks overlap


def test_too_large_overlap_is_rejected():
    with pytest.raises(ValueError):
        chunk_text("aaaa bbbb cccc", size=10, overlap=7)

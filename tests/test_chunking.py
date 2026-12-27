import pytest

from filings_assistant.chunking import chunk_text, compact_tables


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


def test_table_padding_is_removed():
    table = "| a   |   b |\n|-----|-----|\n| 1   |   2 |"
    assert compact_tables(table) == "| a | b |\n| --- | --- |\n| 1 | 2 |"


def test_normal_text_is_unchanged():
    assert compact_tables("normal   text  stays") == "normal   text  stays"


def test_only_table_lines_change():
    page = "Balance sheet\n\n| Cash   |  1,671 |\n|--------|--------|\nSee note 5."
    assert compact_tables(page) == "Balance sheet\n\n| Cash | 1,671 |\n| --- | --- |\nSee note 5."


def test_empty_cell_stays_empty():
    assert compact_tables("| a |    | b |") == "| a |  | b |"

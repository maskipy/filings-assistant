import pytest

from filings_assistant.chunking import chunk_text, compact_tables, structure_chunks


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


TABLE = "| Item | 2022 |\n| --- | --- |\n| Cash | 1,671 |\n| Inventories | 2,904 |"


def test_small_table_stays_whole_with_its_heading():
    chunks, last = structure_chunks(f"## Balance Sheet\n\n{TABLE}")
    assert chunks == [("Balance Sheet", f"## Balance Sheet\n\n{TABLE}")]
    assert last == "Balance Sheet"


def test_heading_starts_a_new_chunk():
    chunks, _ = structure_chunks("Intro text.\n\n## Risks\n\nRisk text.")
    assert [h for h, _ in chunks] == ["", "Risks"]
    assert chunks[1][1] == "## Risks\n\nRisk text."


def test_long_table_repeats_its_header():
    rows = "\n".join(f"| Row {i} | {i},000 |" for i in range(200))
    table = f"| Item | 2022 |\n| --- | --- |\n{rows}"
    chunks, _ = structure_chunks(table, size=500)
    assert len(chunks) > 1
    assert all(c.startswith("| Item | 2022 |\n| --- | --- |") for _, c in chunks)
    assert all(len(c) <= 500 for _, c in chunks)


def test_heading_is_carried_from_the_previous_page():
    chunks, last = structure_chunks("Continued text.", heading="Liquidity")
    assert chunks == [("Liquidity", "Continued text.")]
    assert last == "Liquidity"


def test_long_paragraph_falls_back_to_chunk_text():
    text = " ".join(f"word{i}" for i in range(1000))
    chunks, _ = structure_chunks(text, size=2000)
    assert len(chunks) > 1 and all(len(c) <= 2000 for _, c in chunks)


def test_heading_stays_with_a_long_table():
    rows = "\n".join(f"| Row {i} | {i},000 |" for i in range(200))
    chunks, _ = structure_chunks(f"## A\n\n| Item | 2022 |\n| --- | --- |\n{rows}", size=500)
    assert chunks[0][1].startswith("## A\n\n| Item | 2022 |")
    assert all(heading == "A" for heading, _ in chunks)


def test_consecutive_headings_stay_together():
    chunks, last = structure_chunks("## PART I\n\n## Business\n\nText.")
    assert chunks == [("PART I", "## PART I\n\n## Business\n\nText.")]
    assert last == "Business"


def test_heading_at_end_of_page_is_carried_not_kept():
    chunks, last = structure_chunks("Some text.\n\n## Next section")
    assert chunks == [("", "Some text.")]
    assert last == "Next section"

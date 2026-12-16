from filings_assistant.metrics import recall_at_k, reciprocal_rank

RANKED = [("A", 1), ("A", 7), ("B", 3), ("A", 2), ("C", 9), ("A", 4)]


def test_recall_found_in_top_k():
    assert recall_at_k(RANKED, {("B", 3)}, k=5) == 1.0


def test_recall_missed_beyond_k():
    assert recall_at_k(RANKED, {("A", 4)}, k=5) == 0.0


def test_recall_counts_share_of_several_gold_pages():
    assert recall_at_k(RANKED, {("A", 1), ("Z", 0)}, k=5) == 0.5


def test_reciprocal_rank():
    assert reciprocal_rank(RANKED, {("B", 3)}) == 1 / 3
    assert reciprocal_rank(RANKED, {("Z", 0)}) == 0.0

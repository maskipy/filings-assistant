"""Retrieval metrics computed on ranked pages, each page = (doc_name, page_num)."""

Page = tuple[str, int]


def recall_at_k(ranked: list[Page], gold: set[Page], k: int = 5) -> float:
    """Share of gold pages found in the top k (1.0 or 0.0 when there is one gold page)."""
    if not gold:
        return 0.0
    return len(gold & set(ranked[:k])) / len(gold)


def reciprocal_rank(ranked: list[Page], gold: set[Page]) -> float:
    """1 / position of the first gold page in the ranking; 0.0 if it never appears."""
    for position, page in enumerate(ranked, start=1):
        if page in gold:
            return 1.0 / position
    return 0.0

"""The only module that talks to the embedding provider."""

import voyageai

from filings_assistant.config import settings

MODEL = "voyage-4"
DIM = 1024

RERANK_MODEL = "rerank-3"


_client = voyageai.Client(api_key=settings.voyage_api_key.get_secret_value(), max_retries=5)


def embed_documents(texts: list[str]) -> list[list[float]]:
    r = _client.embed(texts, model=MODEL, input_type="document", output_dimension=DIM)
    return r.embeddings


def embed_query(text: str) -> list[float]:
    r = _client.embed([text], model=MODEL, input_type="query", output_dimension=DIM)
    return r.embeddings[0]


def rerank_order(question: str, texts: list[str]) -> list[int]:
    """Positions of the texts, from most to least relevant to the question."""
    r = _client.rerank(question, texts, model=RERANK_MODEL)
    return [x.index for x in r.results]

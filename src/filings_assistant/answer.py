"""Turn a question and retrieved chunks into an answer with cited pages."""

from pydantic import BaseModel, ConfigDict

from filings_assistant.generate import complete_json
from filings_assistant.metrics import Page
from filings_assistant.retrieve import Hit

CONTEXT_CHUNKS = 8  # chunks shown to the model

SYSTEM = """You answer questions about company filings using ONLY the numbered passages provided.
Rules:
- Use only facts from the passages. Never use outside knowledge.
- Follow every instruction in the question: which statement to use, units, rounding.
- Show the key figures you used, then give the final answer.
- Put in "sources" the numbers of the passages you used.
- If the passages do not contain what is needed, set "found" to false,
  "answer" to "not found" and "sources" to []."""


class LLMAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")  # strict schema: no extra fields allowed

    answer: str
    sources: list[int]
    found: bool


def build_context(hits: list[Hit]) -> str:
    return "\n\n".join(
        f"[{i}] ({doc}, page {page})\n{text}"
        for i, (doc, page, _, text) in enumerate(hits, start=1)
    )


def answer_question(question: str, hits: list[Hit]) -> dict:
    hits = hits[:CONTEXT_CHUNKS]
    user = f"Passages:\n{build_context(hits)}\n\nQuestion: {question}"
    raw = complete_json(SYSTEM, user, LLMAnswer.model_json_schema())
    out = LLMAnswer.model_validate_json(raw)  # raises if the reply is malformed

    cited: list[Page] = []
    for n in out.sources:
        if 1 <= n <= len(hits) and (hits[n - 1][0], hits[n - 1][1]) not in cited:
            cited.append((hits[n - 1][0], hits[n - 1][1]))
    return {"answer": out.answer, "found": out.found, "cited_pages": cited}
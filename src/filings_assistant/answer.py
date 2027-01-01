"""Turn a question and retrieved chunks into an answer with cited pages."""

from pydantic import BaseModel, ConfigDict

from filings_assistant.generate import complete_json
from filings_assistant.metrics import Page
from filings_assistant.retrieve import Hit

CONTEXT_CHUNKS = 8  # chunks shown to the model

SYSTEM = """You answer questions about company filings using ONLY the numbered passages provided.
Rules:
- if the question is yes/no, final must start with "Yes" or "No".
- if the question asks for several items, give every item found in the passages.
- Use only facts from the passages. Never use outside knowledge.
- Follow every instruction in the question: which statement to use, units, rounding.
- In "answer", show the key figures you used, then give the final answer.
- In "final", give only the final answer, short, with units (e.g. "$3,817 million", "Yes")
- Put in "sources" the numbers of the passages you used.
- If the passages clearly show that there is none of something (for example, a complete list
  without it), this is an answer: set "found" to true and "final" to "None" or "0" with units.
  If the passages simply do not mention it, this is not proof.
- If the passages do not contain what is needed, set "found" to false,
  "answer" and "final" to "not found" and "sources" to []."""

NO_CONTEXT_SYSTEM = """You answer questions about company filings from your own knowledge.
Follow every instruction in the question: units, rounding.
In "final", give only the final answer, short, with units.
If you do not know, set "found" to false and "answer" and "final" to "not found".
Set "sources" to []."""


class LLMAnswer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer: str
    final: str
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
    return {"answer": out.answer, "found": out.found, "final": out.final, "cited_pages": cited}


def answer_without_context(question: str) -> dict:
    """Memorization baseline: same question, no documents."""
    raw = complete_json(NO_CONTEXT_SYSTEM, f"Question: {question}", LLMAnswer.model_json_schema())
    out = LLMAnswer.model_validate_json(raw)
    return {"answer": out.answer, "final": out.final, "found": out.found, "cited_pages": []}

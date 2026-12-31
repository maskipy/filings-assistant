"""LLM judge: grade an answer against the FinanceBench reference answer."""

from typing import Literal

from groq import BadRequestError
from pydantic import BaseModel, ConfigDict

from filings_assistant.generate import JUDGE_MODEL, complete_json

JUDGE_SYSTEM = """You grade an answer to a financial question against the reference answer.
Verdicts:
- "correct": the final answer matches the reference. Numbers count as matching within 1%
  after converting units ($1,577 million = $1.577 billion = $1577.00 when the question asks
  for USD millions). For yes/no or explanatory questions, the main conclusion must match
  and no key fact may contradict the reference.
- "incorrect": a wrong number, a wrong conclusion, or a key fact that contradicts the reference.
- "refused": the answer says the information was not found.
Keep "reason" to one short sentence."""


class Verdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    verdict: Literal["correct", "incorrect", "refused"]
    reason: str


def grade(question: str, reference: str, final: str, answer: str) -> dict:
    user = (
        f"Question: {question}\n\nReference answer: {reference}\n\n"
        f"Final answer to grade: {final}\n\nFull answer to grade: {answer}"
    )
    schema = Verdict.model_json_schema()
    fallback = False
    try:
        raw = complete_json(JUDGE_SYSTEM, user, schema, model=JUDGE_MODEL)
    except BadRequestError as exc:
        if "json_validate_failed" not in str(exc):
            raise
        user += '\n\nReply only with a JSON object with the keys "verdict" and "reason".'
        raw = complete_json(JUDGE_SYSTEM, user, schema, model=JUDGE_MODEL, strict=False)
        fallback = True

    result = Verdict.model_validate_json(raw).model_dump()
    if fallback:
        result["judge_fallback"] = True
    return result

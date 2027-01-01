"""The only module that talks to the LLM providers."""

from groq import Groq
from openai import OpenAI

from filings_assistant.config import settings

ANSWER_PROVIDER = settings.answer_provider
ANSWER_MODEL = {"groq": "openai/gpt-oss-120b", "cerebras": "gpt-oss-120b"}[ANSWER_PROVIDER]
ANSWER_EFFORT = "medium"
JUDGE_MODEL = "openai/gpt-oss-20b"  # the judge always runs on Groq
JUDGE_EFFORT = "low"

_groq = Groq(api_key=settings.groq_api_key.get_secret_value(), max_retries=5)
_answer_client = _groq
if ANSWER_PROVIDER == "cerebras":
    _answer_client = OpenAI(
        base_url="https://api.cerebras.ai/v1",
        api_key=settings.cerebras_api_key.get_secret_value(),
        max_retries=5,
    )


def complete_json(
    system: str, user: str, schema: dict, model: str = ANSWER_MODEL, strict: bool = True
) -> str:
    """One chat completion whose reply must follow the JSON schema when strict is True.
    Returns the raw JSON text."""
    client = _answer_client if model == ANSWER_MODEL else _groq
    effort = ANSWER_EFFORT if model == ANSWER_MODEL else JUDGE_EFFORT
    extra = {"reasoning_effort": effort} if "gpt-oss" in model else {}
    if strict:
        rf = {
            "type": "json_schema",
            "json_schema": {"name": "reply", "schema": schema, "strict": True},
        }
    else:
        rf = {"type": "json_object"}

    r = client.chat.completions.create(
        model=model,
        temperature=0,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format=rf,
        **extra,
    )
    return r.choices[0].message.content

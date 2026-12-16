"""The only module that talks to the LLM provider."""

from groq import Groq

from filings_assistant.config import settings

ANSWER_MODEL = "openai/gpt-oss-120b"

_client = Groq(api_key=settings.groq_api_key.get_secret_value(), max_retries=5)


def complete_json(system: str, user: str, schema: dict, model: str = ANSWER_MODEL) -> str:
    """One chat completion whose reply must follow the JSON schema. Returns the raw JSON text."""
    r = _client.chat.completions.create(
        model=model,
        temperature=0,  # as repeatable as possible: same input, same answer
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        response_format={
            "type": "json_schema",
            "json_schema": {"name": "reply", "schema": schema, "strict": True},
        },
    )
    return r.choices[0].message.content
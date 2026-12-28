"""Find which companies a question is about, using only the question text."""

import re

# short names used in questions that don't match the filing prefix (extend from the dev check)
ALIASES = {
    "ulta": "ULTABEAUTY",
    "cvs": "CVSHEALTH",
    "mgm": "MGMRESORTS",
    "jpm": "JPMORGAN",
    "jnj": "JOHNSON_JOHNSON",
}


def company_of(doc_name: str) -> str:
    """'JOHNSON_JOHNSON_2022_10K' -> 'JOHNSON_JOHNSON'; 'Pfizer_2021_10K' -> 'PFIZER'."""
    return re.match(r"(.+?)_\d{4}", doc_name).group(1).upper()


def _key(name: str) -> str:
    return re.sub(r"[^a-z0-9]", "", name.lower())


def companies_in(question: str, companies: set[str]) -> set[str]:
    """Companies whose name appears in the question, as 1 to 3 consecutive words."""
    words = re.findall(r"[a-z0-9]+", question.lower())
    grams = {"".join(words[i : i + n]) for n in (1, 2, 3) for i in range(len(words) - n + 1)}
    by_key = {_key(c): c for c in companies}
    found = {by_key[g] for g in grams if g in by_key}
    found |= {ALIASES[g] for g in grams if ALIASES.get(g) in companies}
    return found


def filings_for(question: str, doc_names: list[str]) -> list[str] | None:
    """The filings of the companies named in the question, or None to search everything."""
    companies = {company_of(d) for d in doc_names}
    found = companies_in(question, companies)
    return [d for d in doc_names if company_of(d) in found] or None

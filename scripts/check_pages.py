"""For 10 questions, find which page contains the gold evidence and compare with the gold page."""

import psycopg

from filings_assistant.config import settings


def norm(s: str) -> str:
    return " ".join(s.split())


with psycopg.connect(settings.database_url) as conn:
    qs = conn.execute(
        "SELECT id, doc_name, evidence FROM questions ORDER BY id LIMIT 10"
    ).fetchall()
    for qid, doc, evidence in qs:
        ev = evidence[0]
        snippet = norm(ev["evidence_text"])[:60]
        pages = conn.execute(
            "SELECT page_num, text FROM pages WHERE doc_name = %s", (doc,)
        ).fetchall()
        found = [p for p, t in pages if snippet in norm(t)]
        print(f"{qid}: gold={ev['evidence_page_num']} found={found}")

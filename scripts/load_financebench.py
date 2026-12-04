"""Load the FinanceBench open sample into Postgres with a fixed dev/test split."""

import json
import random
from collections import Counter
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb

from filings_assistant.config import settings

SRC = Path("data/raw/financebench_merged.jsonl")
N_DEV = 50
SEED = 42  # fixed seed = the same split every time, on every machine

rows = [json.loads(line) for line in SRC.read_text().splitlines() if line.strip()]
rows.sort(key=lambda r: r["financebench_id"])
random.Random(SEED).shuffle(rows)
for i, r in enumerate(rows):
    r["split"] = "dev" if i < N_DEV else "test"

UPSERT = """
INSERT INTO questions (id, company, doc_name, doc_type, doc_period, question_type,
    question_reasoning, question, answer, justification, evidence, split)
VALUES (%(financebench_id)s, %(company)s, %(doc_name)s, %(doc_type)s, %(doc_period)s,
    %(question_type)s, %(question_reasoning)s, %(question)s, %(answer)s,
    %(justification)s, %(evidence)s, %(split)s)
ON CONFLICT (id) DO UPDATE SET split = EXCLUDED.split, evidence = EXCLUDED.evidence
"""

with psycopg.connect(settings.database_url) as conn:
    for r in rows:
        conn.execute(UPSERT, {**r, "evidence": Jsonb(r["evidence"])})

print(f"loaded {len(rows)} questions")
print(Counter((r["split"], r["question_type"]) for r in rows))

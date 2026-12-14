"""Embed every chunk that has no embedding yet. Safe to stop and re-run."""

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from filings_assistant.config import settings
from filings_assistant.embed import embed_documents

BATCH = 128  # about 64K tokens per request

with psycopg.connect(settings.database_url) as conn:
    register_vector(conn)
    total = conn.execute("SELECT count(*) FROM chunks WHERE embedding IS NULL").fetchone()[0]
    done = 0
    while rows := conn.execute(
        "SELECT id, text FROM chunks WHERE embedding IS NULL ORDER BY id LIMIT %s", (BATCH,)
    ).fetchall():
        vectors = embed_documents([text for _, text in rows])
        with conn.cursor() as cur:
            cur.executemany(
                "UPDATE chunks SET embedding = %s WHERE id = %s",
                [
                    (np.array(v, dtype=np.float32), cid)
                    for (cid, _), v in zip(rows, vectors, strict=True)
                ],
            )
        conn.commit()  # one commit per batch: a crash loses at most one batch
        done += len(rows)
        print(f"{done}/{total}")

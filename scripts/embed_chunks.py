"""Embed every chunk that has no embedding yet. Safe to stop and re-run."""

import argparse
import time

import numpy as np
from psycopg import sql

from filings_assistant.db import connect
from filings_assistant.embed import embed_documents

parser = argparse.ArgumentParser()
parser.add_argument("--doc", help="only embed this filing (doc_name)")
parser.add_argument("--table", default="chunks", help="chunks table to embed")
parser.add_argument("--batch", type=int, default=128, help="chunks per request")
parser.add_argument("--pause", type=float, default=0, help="seconds to wait between requests")
args = parser.parse_args()

TABLE = sql.Identifier(args.table)
PENDING = sql.SQL("""SELECT id, text FROM {table}
             WHERE embedding IS NULL AND (%(doc)s::text IS NULL OR doc_name = %(doc)s)
             ORDER BY id LIMIT %(n)s""").format(table=TABLE)
UPDATE = sql.SQL("UPDATE {table} SET embedding = %s WHERE id = %s").format(table=TABLE)

with connect() as conn:
    done = 0
    while rows := conn.execute(PENDING, {"doc": args.doc, "n": args.batch}).fetchall():
        vectors = embed_documents([text for _, text in rows])
        with conn.cursor() as cur:
            cur.executemany(
                UPDATE,
                [
                    (np.array(v, dtype=np.float32), cid)
                    for (cid, _), v in zip(rows, vectors, strict=True)
                ],
            )
        conn.commit()
        done += len(rows)
        print(f"{done} chunks embedded")
        time.sleep(args.pause)

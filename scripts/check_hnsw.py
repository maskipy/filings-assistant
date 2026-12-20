"""Check whether within_doc search returns the full n chunks, and whether it uses HNSW."""

import numpy as np

from filings_assistant.db import connect
from filings_assistant.embed import embed_query
from filings_assistant.retrieve import SEARCH, search_chunks

QUESTIONS = "SELECT id, doc_name, question FROM questions WHERE split = 'dev' ORDER BY id LIMIT 5"
COUNT = "SELECT count(*) FROM chunks WHERE doc_name = %s"

with connect() as conn:
    for qid, doc, question in conn.execute(QUESTIONS).fetchall():
        in_filing = conn.execute(COUNT, (doc,)).fetchone()[0]
        hits = search_chunks(conn, question, n=20, doc_name=doc)
        q = np.array(embed_query(question), dtype=np.float32)
        plan = conn.execute("EXPLAIN " + SEARCH, {"q": q, "doc": doc, "n": 20}).fetchall()
        uses_hnsw = any("chunks_embedding_hnsw" in line[0] for line in plan)
        print(f"{qid}  chunks in filing={in_filing:4}  hits={len(hits):2}  hnsw={uses_hnsw}")

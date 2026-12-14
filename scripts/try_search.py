import sys

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from filings_assistant.config import settings
from filings_assistant.embed import embed_query

question = sys.argv[1]
q = np.array(embed_query(question), dtype=np.float32)

with psycopg.connect(settings.database_url) as conn:
    register_vector(conn)
    rows = conn.execute(
        """SELECT doc_name, page_num, 1 - (embedding <=> %s) AS similarity
           FROM chunks ORDER BY embedding <=> %s LIMIT 5""",
        (q, q),
    ).fetchall()
for doc, page, sim in rows:
    print(f"{sim:.3f}  {doc}  p.{page}")

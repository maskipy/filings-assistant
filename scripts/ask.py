"""Ask one question from the terminal and see the answer, its citations and the retrieved pages."""

import argparse

from filings_assistant.answer import answer_question
from filings_assistant.db import connect
from filings_assistant.retrieve import search_chunks, top_pages

parser = argparse.ArgumentParser()
parser.add_argument("question")
parser.add_argument("--doc", help="only search this filing")
args = parser.parse_args()

with connect() as conn:
    hits = search_chunks(conn, args.question, n=20, doc_name=args.doc)

result = answer_question(args.question, hits)
print("ANSWER:", result["answer"])
print("FOUND: ", result["found"])
print("CITED: ", result["cited_pages"])
print("TOP 5: ", top_pages(hits))

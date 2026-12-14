import voyageai

from filings_assistant.config import settings

vo = voyageai.Client(api_key=settings.voyage_api_key.get_secret_value())
r = vo.embed(
    ["3M capital expenditure 2018", "Purchases of property, plant and equipment"],
    model="voyage-4",
    input_type="document",
)
print(len(r.embeddings), len(r.embeddings[0]), r.total_tokens)

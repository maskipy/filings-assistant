CREATE INDEX IF NOT EXISTS chunks_v2_embedding_hnsw
    ON chunks_v2 USING hnsw (embedding vector_cosine_ops);
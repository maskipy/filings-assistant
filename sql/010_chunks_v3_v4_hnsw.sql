CREATE INDEX IF NOT EXISTS chunks_v3_embedding_hnsw
    ON chunks_v3 USING hnsw (embedding vector_cosine_ops);

CREATE INDEX IF NOT EXISTS chunks_v4_embedding_hnsw
    ON chunks_v4 USING hnsw (embedding vector_cosine_ops);
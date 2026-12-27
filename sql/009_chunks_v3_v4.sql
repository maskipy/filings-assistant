CREATE TABLE IF NOT EXISTS chunks_v3 (
    id         bigserial PRIMARY KEY,
    doc_name   text NOT NULL,
    page_num   int  NOT NULL,
    chunk_idx  int  NOT NULL,            -- position of the chunk within its page
    text       text NOT NULL,
    embedding  vector(1024),             
    UNIQUE (doc_name, page_num, chunk_idx),
    FOREIGN KEY (doc_name, page_num) REFERENCES pages_v2 (doc_name, page_num)
);

CREATE TABLE IF NOT EXISTS chunks_v4 (
    id         bigserial PRIMARY KEY,
    doc_name   text NOT NULL,
    page_num   int  NOT NULL,
    chunk_idx  int  NOT NULL,            -- position of the chunk within its page
    text       text NOT NULL,
    embedding  vector(1024),             
    UNIQUE (doc_name, page_num, chunk_idx),
    FOREIGN KEY (doc_name, page_num) REFERENCES pages_v2 (doc_name, page_num)
);
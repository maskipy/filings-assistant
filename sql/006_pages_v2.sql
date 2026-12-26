CREATE TABLE IF NOT EXISTS pages_v2 (
    doc_name  text NOT NULL,
    page_num  int  NOT NULL, 
    text      text NOT NULL,
    PRIMARY KEY (doc_name, page_num)
);
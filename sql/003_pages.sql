CREATE TABLE IF NOT EXISTS pages (
    doc_name  text NOT NULL,
    page_num  int  NOT NULL, -- 0-based; matches FinanceBench evidence_page_num (checked 7/10 exact) 
    text      text NOT NULL,
    PRIMARY KEY (doc_name, page_num)
);
CREATE TABLE IF NOT EXISTS questions (
    id                 text PRIMARY KEY,          -- financebench_id
    company            text NOT NULL,
    doc_name           text NOT NULL,
    doc_type           text,
    doc_period         int,
    question_type      text,
    question_reasoning text,
    question           text NOT NULL,
    answer             text NOT NULL,
    justification      text,
    evidence           jsonb NOT NULL,            -- list of {evidence_text, evidence_page_num, ...}
    split              text NOT NULL CHECK (split IN ('dev', 'test'))
);
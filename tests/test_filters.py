from filings_assistant.filters import companies_in, company_of, filings_for

DOCS = ["3M_2022_10K", "COCACOLA_2022_10K", "JOHNSON_JOHNSON_2022_10K", "Pfizer_2021_10K"]
COMPANIES = {company_of(d) for d in DOCS}


def test_company_of_handles_underscores_and_case():
    assert company_of("JOHNSON_JOHNSON_2022_10K") == "JOHNSON_JOHNSON"
    assert company_of("AMCOR_2023Q2_10Q") == "AMCOR"
    assert company_of("Pfizer_2021_10K") == "PFIZER"


def test_multi_word_names_and_aliases():
    assert companies_in("What was Coca-Cola's FY2022 revenue?", COMPANIES) == {"COCACOLA"}
    assert companies_in("Did Johnson & Johnson pay a dividend?", COMPANIES) == {"JOHNSON_JOHNSON"}
    assert companies_in("Is JnJ's EPS growing?", COMPANIES) == {"JOHNSON_JOHNSON"}


def test_whole_words_only():
    assert companies_in("Capex rose to $23m in FY2022.", COMPANIES) == set()
    assert companies_in("How did 3M's margin change?", COMPANIES) == {"3M"}


def test_no_company_means_search_everything():
    assert filings_for("Were any board nominees rejected?", DOCS) is None
    assert filings_for("What did Pfizer acquire?", DOCS) == ["Pfizer_2021_10K"]

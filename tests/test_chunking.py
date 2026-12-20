from finleak.pdf_reader import remove_boilerplate, table_to_text
from finleak.sections import match_heading, split_sections


def test_headings():
    assert match_heading("3. Fees and Commercial Terms") == ("3", "Fees and Commercial Terms")
    assert match_heading("ARTICLE III - FEES AND PAYMENT") == ("III", "Fees and Payment")
    assert match_heading("Section 4: Invoicing") == ("4", "Invoicing")
    assert match_heading("GOVERNING LAW") == ("", "Governing Law")
    assert match_heading("3.1 The Customer will pay $40 per line.") is None
    assert match_heading("Section 5 shall survive termination.") is None


def test_boilerplate_removed():
    pages = [
        (1, ["CONFIDENTIAL | ACME-001", "1. Term", "Page 1"]),
        (2, ["CONFIDENTIAL | ACME-001", "2. Fees", "Page 2"]),
    ]
    assert remove_boilerplate(pages) == [(1, ["1. Term"]), (2, ["2. Fees"])]


def test_table_to_text():
    assert table_to_text([["Tier", "Discount"], ["> 500", "5%"], [None, None]]) == \
        "| Tier | Discount |\n| > 500 | 5% |"


def test_ten_sections_give_ten_chunks():
    lines = []
    for n in range(1, 11):
        lines += [f"{n}. Topic Number {n}", f"{n}.1 First clause of section {n}.", f"{n}.2 Second clause."]
    sections = split_sections([(1, lines)])
    assert len(sections) == 10
    assert [s.number for s in sections] == [str(n) for n in range(1, 11)]


def test_sections_keep_tables_and_join_wrapped_lines():
    pages = [
        (1, ["1. Fees", "1.1 The customer pays forty dollars per", "line every month."]),
        (2, ["| Tier | Discount |\n| > 500 | 5% |", "2. Governing Law", "2.1 Florida law applies."]),
    ]
    fees, law = split_sections(pages)
    assert fees.title == "Fees" and law.title == "Governing Law"
    assert (fees.page_start, fees.page_end) == (1, 2)
    assert fees.paragraphs == ["1.1 The customer pays forty dollars per line every month.",
                               "| Tier | Discount |\n| > 500 | 5% |"]

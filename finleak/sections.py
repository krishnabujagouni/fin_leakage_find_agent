"""Split cleaned PDF lines into sections.

Heading styles: "3. Fees", "Section 3: Fees", "ARTICLE III - FEES", "FEES AND PAYMENT".
"""
import re
from dataclasses import dataclass, field

KEYWORD_HEADING = re.compile(r"^(?:section|article|clause)\s+(\d{1,3}|[IVXLC]{1,6})\b\s*[.:\-]?\s*(.*)$", re.I)
NUMBERED_HEADING = re.compile(r"^(\d{1,2})\.\s+([A-Z][^.;:]{1,80})$")
CAPS_HEADING = re.compile(r"^[A-Z][A-Z &,/'\-]{3,60}$")
CLAUSE_START = re.compile(r"^(\d{1,2}\.\d{1,2}|\([a-z0-9]{1,3}\))\s")
SMALL_WORDS = {"and", "or", "of", "the", "for", "to", "in", "on", "a", "an", "by", "with"}


@dataclass
class Section:
    index: int
    number: str
    title: str
    page_start: int
    page_end: int
    paragraphs: list = field(default_factory=list)


def nice_title(title):
    title = title.strip(" -:.")
    if not title.isupper():
        return title
    words = title.lower().split()
    return " ".join(w if i and w in SMALL_WORDS else w.capitalize() for i, w in enumerate(words))


def match_heading(line):
    """Return (number, title) if the line is a heading, else None."""
    m = KEYWORD_HEADING.match(line)
    if m:
        title = m.group(2).strip()
        if not title or (title[0].isupper() and not title.endswith(".") and len(title.split()) <= 10):
            return m.group(1), nice_title(title)
        return None
    m = NUMBERED_HEADING.match(line)
    if m and len(m.group(2).split()) <= 10:
        return m.group(1), nice_title(m.group(2))
    if CAPS_HEADING.match(line) and len(line.split()) <= 8:
        return "", nice_title(line)
    return None


def split_sections(pages):
    sections = []
    current = Section(0, "0", "Preamble", 1, 1)
    lines = []

    def close_section():
        current.paragraphs = build_paragraphs(lines)
        if current.paragraphs:
            current.index = len(sections)
            sections.append(current)

    for page_number, page_lines in pages:
        for line in page_lines:
            heading = match_heading(line)
            if heading:
                close_section()
                number, title = heading
                current = Section(0, number or str(len(sections) + 1), title, page_number, page_number)
                lines = []
            else:
                lines.append(line)
                current.page_end = page_number
    close_section()
    return sections


def build_paragraphs(lines):
    """Join PDF-wrapped lines back into clauses/paragraphs. Tables stay separate blocks."""
    numbered = any(CLAUSE_START.match(l) for l in lines)
    paragraphs = []
    for line in lines:
        is_table = line.startswith("|")
        new_paragraph = (
            not paragraphs
            or is_table
            or paragraphs[-1].startswith("|")
            or CLAUSE_START.match(line)
            or (not numbered and paragraphs[-1][-1] in ".:;!?" and line[0].isupper())
        )
        if new_paragraph:
            paragraphs.append(line)
        else:
            paragraphs[-1] += " " + line
    return paragraphs

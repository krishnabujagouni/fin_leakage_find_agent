"""Read a PDF with pdfplumber: text lines + tables, in reading order.

Each table becomes one block of rows like "| Tier | Discount |" so it stays
together. Running headers/footers and page numbers are removed.
"""
import re
from collections import Counter

import pdfplumber

PAGE_NUMBER = re.compile(r"^(page\s*)?\d+(\s*(of|/)\s*\d+)?$", re.I)


def table_to_text(rows):
    lines = []
    for row in rows:
        cells = [(cell or "").replace("\n", " ").strip() for cell in row]
        if any(cells):
            lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def read_pdf(path):
    """Return a list of (page_number, lines)."""
    pages = []
    with pdfplumber.open(path) as pdf:
        for number, page in enumerate(pdf.pages, start=1):
            tables = page.find_tables()
            boxes = [t.bbox for t in tables]

            def outside_tables(obj):
                if obj["object_type"] != "char":
                    return True
                return not any(x0 <= obj["x0"] <= x1 and top <= obj["top"] <= bottom
                               for x0, top, x1, bottom in boxes)

            items = [(line["top"], line["text"])
                     for line in page.filter(outside_tables).extract_text_lines()]
            items += [(t.bbox[1], table_to_text(t.extract())) for t in tables]
            items.sort(key=lambda item: item[0])
            pages.append((number, [text for _, text in items]))
    return remove_boilerplate(pages)


def remove_boilerplate(pages):
    """Drop page numbers and lines repeated on most pages (headers/footers)."""
    def signature(line):
        return re.sub(r"\d+", "#", line.strip().lower())

    repeated = set()
    if len(pages) > 1:
        counts = Counter(sig for _, lines in pages for sig in {signature(l) for l in lines})
        repeated = {sig for sig, n in counts.items() if n >= 0.6 * len(pages)}

    cleaned = []
    for number, lines in pages:
        keep = [l.strip() for l in lines
                if l.strip() and not PAGE_NUMBER.match(l.strip()) and signature(l) not in repeated]
        cleaned.append((number, keep))
    return cleaned

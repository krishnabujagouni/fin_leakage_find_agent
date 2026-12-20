"""PDF -> one chunk per section, each with id, hash, text and metadata."""
import hashlib
import re
from pathlib import Path

from . import config
from .pdf_reader import read_pdf
from .sections import split_sections

# OpenAI embedding models accept up to 8192 tokens; this keeps very long
# sections under that limit for the vector only (the full text is still stored).
MAX_EMBED_CHARS = 24000


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def chunk_pdf(path):
    path = Path(path)
    doc_id = re.sub(r"[^a-z0-9]+", "-", path.stem.lower()).strip("-")
    vendor = re.split(r"[_\-\s]", path.stem)[0]
    file_hash = sha256(path.read_bytes())

    chunks = []
    for section in split_sections(read_pdf(path)):
        if section.title.lower() in config.SKIP_SECTIONS:
            continue
        text = "\n".join(section.paragraphs)
        header = f"{vendor} | Section {section.number}: {section.title}"
        chunks.append({
            "id": f"{doc_id}#s{section.index:03d}",
            "embed_text": f"{header}\n{text}"[:MAX_EMBED_CHARS],
            "metadata": {
                "doc_id": doc_id,
                "source_file": path.name,
                "file_hash": file_hash,
                "vendor": vendor,
                "section_number": section.number,
                "section_title": section.title,
                "page_start": section.page_start,
                "page_end": section.page_end,
                "has_table": any(p.startswith("|") for p in section.paragraphs),
                "char_count": len(text),
                "chunk_hash": sha256(text.encode("utf-8")),
                "text": text,
            },
        })
    return chunks

# Fin Leakage Find Agent

This project prepares vendor contract PDFs for search. It splits each PDF into chunks, stores them in **Pinecone**, and lets you search for the clauses where money can leak: price caps, discounts, service credits and fees.

## Flow

```
data/inbox/*.pdf
  -> pdfplumber: text + tables (each table becomes "| a | b |" rows)
  -> remove repeated headers/footers and page numbers
  -> split into sections by heading: one section = one chunk (10 sections -> 10 chunks)
  -> embed with OpenAI (text-embedding-3-small, 1536 dimensions)
  -> Pinecone document index: our vector + BM25 text + metadata (incl. chunk_hash)
  -> PDF moves to data/processed/
```

## Hybrid search (BM25 + dense)

We create the embeddings ourselves (OpenAI) and store them in the `embedding` field. Pinecone builds a BM25 full-text index on `text` and `section_title`. Each search runs both:

- **BM25** finds exact words such as "2.5%", "true-up" or "forfeited".
- **Dense** finds the same meaning in different words, such as "price increase cap" matching "increases above the cap are void".

Pinecone merges the two rankings with reciprocal rank fusion (RRF). Metadata fields such as `vendor` and `doc_id` need no schema entry and can be filtered with `$eq`.

Each record in Pinecone has:

| field | meaning |
|---|---|
| `_id` | `<doc_id>#s003` (the 4th section of the PDF, counting from 0) |
| `embedding` | OpenAI vector (dense ranking) |
| `chunk_hash` | SHA-256 of the chunk text |
| `file_hash` | SHA-256 of the PDF file |
| `text` | chunk text |
| `doc_id, source_file, vendor` | document info (vendor = first word of the file name) |
| `section_number, section_title` | which section this is |
| `page_start, page_end, has_table, char_count` | extra info |

When a PDF is ingested again, its old chunks are deleted first, so you never get duplicates.

Text before the first heading (title, parties) becomes a `Preamble` chunk. Sections listed in `SKIP_SECTIONS` in `config.py` (Signatures) are not stored. If a section is very long, only its first 24,000 characters are embedded, to stay under the OpenAI token limit. The full text is still stored.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # add OPENAI_API_KEY and PINECONE_API_KEY
```

## Usage

```powershell

python main.py ingest             # store in Pinecone, move PDFs to data/processed
python main.py search "annual price increase cap" --vendor Acme
pytest
```

## Files

```
finleak/config.py          settings from .env
finleak/pdf_reader.py      pdfplumber text + tables, header/footer removal
finleak/sections.py        heading detection -> sections
finleak/chunker.py         chunks with id, hash, metadata
finleak/embeddings.py      OpenAI embeddings
finleak/pinecone_store.py  hybrid index schema, delete old chunks, upsert, BM25+dense search
main.py                    preview / ingest / search
```

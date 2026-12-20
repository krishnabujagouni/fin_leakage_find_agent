"""
python main.py preview                 # show section chunks of PDFs in data/inbox (no API keys needed)
python main.py ingest                  # chunk + embed + store PDFs from data/inbox in Pinecone
python main.py search "price increase cap" --vendor Acme
"""
import argparse
import shutil
import sys

from finleak import config
from finleak.chunker import chunk_pdf

sys.stdout.reconfigure(encoding="utf-8")


def inbox_pdfs():
    return sorted(config.INBOX_DIR.glob("*.pdf"))


def preview(args):
    for pdf in inbox_pdfs():
        chunks = chunk_pdf(pdf)
        print(f"\n=== {pdf.name}: {len(chunks)} sections ===")
        for c in chunks:
            m = c["metadata"]
            print(f"\n[{c['id']}] Section {m['section_number']}: {m['section_title']} "
                  f"pages {m['page_start']}-{m['page_end']} table={m['has_table']} "
                  f"chars={m['char_count']} hash={m['chunk_hash'][:12]}")
            print(m["text"] if args.full else m["text"][:150].replace("\n", " ") + "...")


def ingest(args):
    from finleak.embeddings import Embedder
    from finleak.pinecone_store import delete_document, get_index, upsert_chunks

    pdfs = inbox_pdfs()
    if not pdfs:
        print(f"No PDFs in {config.INBOX_DIR}")
        return
    embedder = Embedder()
    index = get_index(embedder.dimension)
    config.PROCESSED_DIR.mkdir(parents=True, exist_ok=True)

    for pdf in pdfs:
        chunks = chunk_pdf(pdf)
        if not chunks:
            print(f"SKIP {pdf.name}: no text found")
            continue
        delete_document(index, chunks[0]["metadata"]["doc_id"])
        vectors = embedder.embed([c["embed_text"] for c in chunks])
        stored = upsert_chunks(index, chunks, vectors)
        print(f"OK   {pdf.name}: {stored} sections stored")
        if not args.keep:
            shutil.move(str(pdf), str(config.PROCESSED_DIR / pdf.name))


def search(args):
    from finleak.embeddings import Embedder
    from finleak.pinecone_store import get_index, search as pinecone_search

    embedder = Embedder()
    index = get_index(embedder.dimension)
    filters = {"vendor": {"$eq": args.vendor}} if args.vendor else None
    vector = embedder.embed_query(args.query)
    for doc in pinecone_search(index, args.query, vector, args.top_k, filters):
        print(f"\n{doc.score:.4f}  {doc['vendor']} | Section {doc['section_number']}: {doc['section_title']} "
              f"(pages {int(doc['page_start'])}-{int(doc['page_end'])}, hash {doc['chunk_hash'][:12]})")
        print(doc["text"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)

    p = sub.add_parser("preview")
    p.add_argument("--full", action="store_true")
    p.set_defaults(func=preview)

    p = sub.add_parser("ingest")
    p.add_argument("--keep", action="store_true", help="keep PDFs in the inbox")
    p.set_defaults(func=ingest)

    p = sub.add_parser("search")
    p.add_argument("query")
    p.add_argument("--vendor")
    p.add_argument("--top-k", type=int, default=3)
    p.set_defaults(func=search)

    args = parser.parse_args()
    args.func(args)

"""Pinecone document index: our OpenAI vectors + BM25 full-text search.

Schema (ranking fields only, everything else is filterable metadata):
  embedding      dense_vector  <- OpenAI embedding we create ourselves
  text           string        <- BM25 full-text search on the chunk text
  section_title  string        <- BM25 full-text search on the section title
Search runs BM25 and dense together and Pinecone fuses the two rankings (RRF).
"""
from pinecone import DenseVectorQuery, Pinecone, RrfFusion, SchemaBuilder, TextQuery
from pinecone.errors.exceptions import NotFoundError

from . import config

NS = config.PINECONE_NAMESPACE


def get_index(dimension):
    if not config.PINECONE_API_KEY:
        raise SystemExit("PINECONE_API_KEY is missing. Add it to .env.")
    pc = Pinecone(api_key=config.PINECONE_API_KEY)
    if not pc.indexes.exists(config.PINECONE_INDEX):
        print(f"Creating index '{config.PINECONE_INDEX}' ...")
        schema = (
            SchemaBuilder()
            .add_dense_vector_field(name="embedding", dimension=dimension, metric="cosine")
            .add_string_field(name="text", full_text_search={"language": "en", "stemming": True})
            .add_string_field(name="section_title", full_text_search={"language": "en"})
            .build()
        )
        pc.indexes.create(
            name=config.PINECONE_INDEX,
            schema=schema,
            deployment={"deployment_type": "managed",
                        "cloud": config.PINECONE_CLOUD, "region": config.PINECONE_REGION},
        )  # waits until the index is ready
    return pc.index(name=config.PINECONE_INDEX)


def delete_document(index, doc_id):
    """Remove old chunks of a document before re-ingesting it."""
    try:
        index.documents.delete(namespace=NS, filter={"doc_id": {"$eq": doc_id}})
    except NotFoundError:  # first ingest: namespace does not exist yet, nothing to delete
        pass


def upsert_chunks(index, chunks, vectors):
    documents = [
        {"_id": chunk["id"], "embedding": vector, **chunk["metadata"]}
        for chunk, vector in zip(chunks, vectors)
    ]
    for i in range(0, len(documents), 50):
        index.documents.upsert(namespace=NS, documents=documents[i:i + 50])
    return len(documents)


def search(index, query, vector, top_k=3, filters=None):
    """Hybrid search: BM25 on text + dense similarity, fused with RRF."""
    result = index.documents.search(
        namespace=NS,
        top_k=top_k,
        score_by=[
            TextQuery(query=query, fields=["text", "section_title"]),
            DenseVectorQuery(values=vector, field="embedding"),
        ],
        fusion=RrfFusion(),
        filter=filters,
        include_fields=["*"],
    )
    return result.matches

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
INBOX_DIR = ROOT / "data" / "inbox"          # put PDFs here
PROCESSED_DIR = ROOT / "data" / "processed"  # PDFs move here after ingest

load_dotenv(ROOT / ".env")

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY", "")
PINECONE_INDEX = os.getenv("PINECONE_INDEX", "fin-leakage-hybrid")
PINECONE_NAMESPACE = os.getenv("PINECONE_NAMESPACE", "contracts")
PINECONE_CLOUD = os.getenv("PINECONE_CLOUD", "aws")
PINECONE_REGION = os.getenv("PINECONE_REGION", "us-east-1")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
EMBED_MODEL = os.getenv("EMBED_MODEL", "")  # set in .env, e.g. text-embedding-3-small
EMBED_DIM = os.getenv("EMBED_DIM", "")      # set in .env, e.g. 1536

SKIP_SECTIONS = {"signatures", "signature page"}

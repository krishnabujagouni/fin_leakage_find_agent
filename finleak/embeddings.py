"""OpenAI embeddings. Model and dimension come from .env (EMBED_MODEL, EMBED_DIM)."""
from openai import OpenAI

from . import config


class Embedder:
    def __init__(self):
        missing = [name for name in ("OPENAI_API_KEY", "EMBED_MODEL", "EMBED_DIM")
                   if not getattr(config, name)]
        if missing:
            raise SystemExit(f"Missing in .env: {', '.join(missing)}")
        self.client = OpenAI(api_key=config.OPENAI_API_KEY)
        self.model = config.EMBED_MODEL
        self.dimension = int(config.EMBED_DIM)

    def embed(self, texts):
        texts = list(texts)
        vectors = []
        for i in range(0, len(texts), 100):  # send in batches of 100
            response = self.client.embeddings.create(
                model=self.model, input=texts[i:i + 100], dimensions=self.dimension)
            vectors.extend(item.embedding for item in response.data)
        return vectors

    def embed_query(self, query):
        return self.embed([query])[0]

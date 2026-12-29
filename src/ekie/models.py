"""Thin wrappers around the embedding model and the cross-encoder so tests can swap in stubs."""
import numpy as np


class Embedder:
    def __init__(self, name: str, query_prefix: str = ""):
        from sentence_transformers import SentenceTransformer

        self.name, self.query_prefix = name, query_prefix
        self.model = SentenceTransformer(name, device="cpu")
        get_dim = getattr(self.model, "get_embedding_dimension", None) or self.model.get_sentence_embedding_dimension
        self.dimension = get_dim()

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        return self.model.encode(texts, normalize_embeddings=True, batch_size=32, show_progress_bar=False)

    def embed_query(self, text: str) -> np.ndarray:
        return self.model.encode([self.query_prefix + text], normalize_embeddings=True, show_progress_bar=False)[0]


class Reranker:
    def __init__(self, name: str):
        from sentence_transformers import CrossEncoder

        self.name = name
        self.model = CrossEncoder(name, device="cpu", max_length=256)

    def score(self, query: str, texts: list[str]) -> list[float]:
        if not texts:
            return []
        return [float(s) for s in self.model.predict([(query, t) for t in texts], batch_size=32, show_progress_bar=False)]

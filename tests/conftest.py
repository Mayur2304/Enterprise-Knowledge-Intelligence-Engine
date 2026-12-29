"""Shared fixtures. Unit tests use tiny deterministic stand-ins for the two neural models, so they run in
seconds without downloading anything; tests marked `models` use the real ones."""
import hashlib
import re
import shutil
from pathlib import Path

import numpy as np
import pytest
from qdrant_client import QdrantClient

from ekie.config import load_settings
from ekie.ingest import ingest
from ekie.pipeline import Engine

ROOT = Path(__file__).resolve().parents[1]


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


class HashEmbedder:
    """Bag-of-words hashing into 256 dimensions."""
    name, dimension = "stub-hash-embedder", 256

    def _one(self, text):
        v = np.zeros(self.dimension, dtype=np.float32)
        for w in words(text):
            v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dimension] += 1.0
        return v / (np.linalg.norm(v) or 1.0)

    def embed_documents(self, texts):
        return np.stack([self._one(t) for t in texts])

    def embed_query(self, text):
        return self._one(text)


class OverlapReranker:
    name = "stub-overlap-reranker"

    def score(self, query, texts):
        q = set(words(query))
        return [float(len(q & set(words(t)))) for t in texts]


@pytest.fixture(scope="session")
def settings(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("ekie")
    s = load_settings(ROOT)
    return s.model_copy(update={"paths": s.paths.model_copy(update={"index": tmp / "index", "logs": tmp / "logs", "results": tmp / "results"})})


@pytest.fixture(scope="session")
def qdrant():
    client = QdrantClient(":memory:")
    yield client
    client.close()


@pytest.fixture(scope="session")
def ingest_report(settings, qdrant):
    return ingest(settings, HashEmbedder(), client=qdrant)


@pytest.fixture(scope="session")
def engine(settings, qdrant, ingest_report):
    return Engine(settings, HashEmbedder(), OverlapReranker(), client=qdrant)


@pytest.fixture
def data_copy(settings, tmp_path):
    """A private copy of the corpus that a test may edit."""
    shutil.copytree(settings.paths.data, tmp_path / "data")
    return settings.model_copy(update={"paths": settings.paths.model_copy(update={"data": tmp_path / "data", "index": tmp_path / "index"})})

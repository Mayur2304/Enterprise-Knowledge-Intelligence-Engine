"""Regression check with the real embedding model and reranker on the development questions.

The floors sit just under the values measured when the system was tuned (results/eval_dev.md), so a change
that hurts retrieval or leaks a restricted passage fails the build. Run with: pytest -m models
"""
import json

import pytest
from qdrant_client import QdrantClient

from ekie.evaluation.run import retrieval_record, summarise_retrieval
from ekie.ingest import ingest
from ekie.models import Embedder, Reranker
from ekie.pipeline import Engine

pytestmark = pytest.mark.models


@pytest.fixture(scope="module")
def summaries(settings, tmp_path_factory):
    s = settings.model_copy(update={"paths": settings.paths.model_copy(update={"index": tmp_path_factory.mktemp("real-index")})})
    client = QdrantClient(":memory:")
    embedder = Embedder(s.models.embedding, s.models.query_prefix)
    ingest(s, embedder, client=client)
    engine = Engine(s, embedder, Reranker(s.models.reranker), client=client)
    questions = [json.loads(line) for line in (s.paths.data / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
    dev = [q for q in questions if q["split"] == "dev"]
    out = {v: summarise_retrieval([retrieval_record(q, engine.retrieve(q["question"], q["role"], v)) for q in dev], s.abstention.min_rerank_score)
           for v in ("hybrid", "hybrid_graph")}
    client.close()
    return out


def test_no_restricted_passage_is_exposed(summaries):
    assert all(m["restricted_passages_exposed"] == 0 for m in summaries.values())


def test_retrieval_quality_floors(summaries):
    graph, hybrid = summaries["hybrid_graph"], summaries["hybrid"]
    assert graph["single"]["fully_supported"] >= 0.99
    assert graph["multi"]["fully_supported"] >= 0.90
    assert graph["all"]["context_recall"] >= 0.95
    assert hybrid["all"]["mrr"] >= 0.80
    assert graph["multi"]["fully_supported"] > hybrid["multi"]["fully_supported"]


def test_gate_does_not_block_answerable_questions(summaries):
    assert summaries["hybrid_graph"]["gate_abstained_wrongly"] == 0

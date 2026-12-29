"""Retrieval: dense, lexical, rank fusion, graph traversal, reranking and context assembly.

Access control lives here and nowhere else. Every retriever receives the caller's allowed access labels
and filters before it ranks, so a restricted passage can never be a candidate for an unauthorised role:
  dense   -> Qdrant payload filter
  lexical -> one BM25 index per role, built only from the documents that role may read
  graph   -> edges whose provenance passage is not readable are not traversable
"""
import json
import math
import re
import time
from dataclasses import dataclass, field

from rank_bm25 import BM25Okapi

from .config import Settings
from .graph import GraphResult, GraphRetriever, load_graph
from .ingest import COLLECTION, open_qdrant

VARIANTS = ("dense", "hybrid", "hybrid_graph")
STOPWORDS = set("a an and are as at be by do does for from has have how i in is it its of on or that the this to "
                "was were what when where which who whom whose why will with".split())


def tokenize(text: str) -> list[str]:
    """Lowercase word tokens; hyphenated names are kept whole and also split, so 'checkout-api' matches 'checkout api'."""
    tokens = []
    for tok in re.findall(r"[a-z0-9#]+(?:[-.:][a-z0-9]+)*", text.lower()):
        if tok in STOPWORDS:
            continue
        tokens.append(tok)
        if "-" in tok:
            tokens += [p for p in tok.split("-") if p not in STOPWORDS]
    return tokens


def estimate_tokens(text: str) -> int:
    """Rough size estimate used only to budget the context. Real usage is read from the API response."""
    return math.ceil(len(text) / 4)


def rrf(rankings: list[list[str]], k: int) -> list[tuple[str, float]]:
    """Reciprocal rank fusion: score(d) = sum over rankings of 1 / (k + rank)."""
    scores: dict[str, float] = {}
    for ranking in rankings:
        for rank, cid in enumerate(ranking, 1):
            scores[cid] = scores.get(cid, 0.0) + 1.0 / (k + rank)
    return sorted(scores.items(), key=lambda kv: (-kv[1], kv[0]))


@dataclass
class Passage:
    chunk_id: str
    text: str
    doc_id: str
    title: str
    access: str
    sources: list[str]            # which retrievers produced it: dense, lexical, graph
    rerank_score: float | None = None


@dataclass
class Retrieved:
    variant: str
    passages: list[Passage]
    graph: GraphResult
    path_lines: list[str]
    top_rerank_score: float | None
    context_tokens: int
    timings_ms: dict[str, float] = field(default_factory=dict)

    @property
    def ids(self) -> list[str]:
        return [p.chunk_id for p in self.passages]


class Retriever:
    def __init__(self, settings: Settings, embedder, reranker, client=None):
        self.s = settings
        self.embedder, self.reranker = embedder, reranker
        index = settings.paths.index
        self.chunks = {}
        for line in (index / "chunks.jsonl").read_text(encoding="utf-8").splitlines():
            c = json.loads(line)
            self.chunks[c["chunk_id"]] = c
        self.manifest = json.loads((index / "manifest.json").read_text(encoding="utf-8"))
        self.client = client or open_qdrant(settings)
        self.graph = load_graph(index / "graph.json")
        self.graph_retriever = GraphRetriever(self.graph, settings.retrieval.graph_max_passages, settings.retrieval.graph_max_nodes)
        # One lexical index per role, so restricted text never influences what an employee's query matches.
        self.bm25 = {}
        for role, allowed in settings.roles.items():
            ids = [cid for cid, c in self.chunks.items() if c["access"] in allowed]
            self.bm25[role] = (ids, BM25Okapi([tokenize(self.chunks[cid]["text"]) for cid in ids]))

    def close(self):
        self.client.close()

    # -- individual retrievers -------------------------------------------------------------------
    def dense(self, query: str, role: str, k: int) -> list[str]:
        from qdrant_client import models as qm

        allowed = self.s.allowed_access(role)
        hits = self.client.query_points(
            COLLECTION, query=self.embedder.embed_query(query).tolist(), limit=k, with_payload=True,
            query_filter=qm.Filter(must=[qm.FieldCondition(key="access", match=qm.MatchAny(any=allowed))])).points
        return [h.payload["chunk_id"] for h in hits]

    def lexical(self, query: str, role: str, k: int) -> list[str]:
        self.s.allowed_access(role)
        ids, bm25 = self.bm25[role]
        scores = bm25.get_scores(tokenize(query))
        order = sorted(range(len(ids)), key=lambda i: (-scores[i], ids[i]))[:k]
        return [ids[i] for i in order if scores[i] > 0]

    # -- full pipeline ---------------------------------------------------------------------------
    def retrieve(self, query: str, role: str, variant: str | None = None, rerank: bool = True) -> Retrieved:
        cfg = self.s.retrieval
        variant = variant or cfg.variant
        if variant not in VARIANTS:
            raise ValueError(f"unknown variant: {variant}")
        allowed = set(self.s.allowed_access(role))
        timings: dict[str, float] = {}
        sources: dict[str, list[str]] = {}

        def timed(name, fn):
            start = time.perf_counter()
            out = fn()
            timings[name] = round((time.perf_counter() - start) * 1000, 2)
            return out

        dense = timed("dense", lambda: self.dense(query, role, cfg.dense_k))
        for cid in dense:
            sources.setdefault(cid, []).append("dense")
        if variant == "dense":
            candidates = dense
        else:
            lexical = timed("lexical", lambda: self.lexical(query, role, cfg.lexical_k))
            for cid in lexical:
                sources.setdefault(cid, []).append("lexical")
            candidates = [cid for cid, _ in rrf([dense, lexical], cfg.rrf_k)]
        candidates = candidates[: cfg.rerank_k]

        scores: dict[str, float] = {}
        if rerank:
            values = timed("rerank", lambda: self.reranker.score(query, [self.chunks[c]["text"] for c in candidates]))
            scores = dict(zip(candidates, values))
            candidates = sorted(candidates, key=lambda c: -scores[c])
        top_score = max(scores.values()) if scores else None

        graph = GraphResult(reason="graph retrieval is disabled for this variant")
        graph_ids: list[str] = []
        if variant == "hybrid_graph":
            graph = timed("graph", lambda: self.graph_retriever.retrieve(query, allowed))
            graph_ids = [cid for cid in graph.passages if cid in self.chunks and self.chunks[cid]["access"] in allowed]
            for cid in graph_ids:
                sources.setdefault(cid, []).append("graph")
        path_lines = graph.path_lines(self.graph) if graph.used else []

        # Selection: graph passages are structural evidence the reranker cannot judge (a bridge passage such
        # as "X is owned by team Y" looks irrelevant to the question on its own), so they are taken first,
        # up to their cap; the reranked list fills the rest of the passage and token budget.
        # The relationship lines are part of the prompt, so they are charged to the budget before anything else.
        used = estimate_tokens("\n".join(path_lines))
        chosen: list[str] = []
        for cid in graph_ids + candidates:
            if cid in chosen:
                continue
            cost = estimate_tokens(self.chunks[cid]["text"]) + 12
            if len(chosen) >= cfg.max_passages or used + cost > cfg.context_token_budget:
                break
            used += cost
            chosen.append(cid)
        # Order: interleave reranked and graph passages so both kinds appear near the top of the context.
        ordered, a, b = [], [c for c in candidates if c in chosen], [c for c in graph_ids if c in chosen]
        while a or b:
            for queue in (a, b):
                if queue:
                    cid = queue.pop(0)
                    if cid not in ordered:
                        ordered.append(cid)
        passages = []
        for cid in ordered:
            c = self.chunks[cid]
            if c["access"] in allowed:   # defence in depth; the retrievers have already filtered
                passages.append(Passage(cid, c["text"], c["doc_id"], c["title"], c["access"], sources[cid], scores.get(cid)))
        timings["total"] = round(sum(timings.values()), 2)
        return Retrieved(variant, passages, graph, path_lines, top_score, used, timings)

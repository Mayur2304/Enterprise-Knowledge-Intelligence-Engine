"""The query pipeline: retrieve -> confidence gate -> generate -> validate citations -> trace."""
import hashlib
import json
import os
import threading
import time
import uuid
from datetime import datetime, timezone

from .config import Settings
from .generate import ClaudeGenerator, ExtractiveGenerator, GenerationError, OllamaGenerator, has_credentials, validate_citations
from .models import Embedder, Reranker
from .retrieval import Retrieved, Retriever

NO_ANSWER = "I could not find this in the documents you have access to."


class Engine:
    def __init__(self, settings: Settings, embedder=None, reranker=None, client=None, generator=None):
        self.s = settings
        m = settings.models
        self.retriever = Retriever(settings, embedder or Embedder(m.embedding, m.query_prefix), reranker or Reranker(m.reranker), client)
        self.extractive = ExtractiveGenerator()
        if generator is not None:
            self.generator = generator
        elif m.generator == "claude" or (m.generator == "auto" and has_credentials()):
            self.generator = ClaudeGenerator(m.llm, m.llm_effort, m.llm_fallbacks, m.llm_timeout_seconds)
        elif m.generator == "ollama":
            self.generator = OllamaGenerator(m.ollama_model, m.ollama_url, m.ollama_num_ctx, m.ollama_timeout_seconds)
        else:
            self.generator = self.extractive
        self._log_lock = threading.Lock()
        self._lock = threading.Lock()   # the local vector store and the CPU models are not safe to share across threads

    def close(self):
        self.retriever.close()

    def retrieve(self, question: str, role: str, variant: str | None = None, rerank: bool = True) -> Retrieved:
        with self._lock:
            return self.retriever.retrieve(question, role, variant, rerank)

    def answer(self, question: str, role: str, variant: str | None = None, retrieved: Retrieved | None = None) -> dict:
        started = time.perf_counter()
        trace_id = uuid.uuid4().hex
        r = retrieved or self.retrieve(question, role, variant)
        warnings: list[str] = []
        usage = {"input_tokens": 0, "output_tokens": 0, "cost_usd": None}
        generator_name, model, citations, dropped = "none", None, [], 0
        gen_ms = 0.0

        # Gate: with no passage, or nothing the reranker considers relevant, do not call the LLM at all.
        threshold = self.s.abstention.min_rerank_score
        if not r.passages:
            answerable, answer, reason = False, NO_ANSWER, "no_passages"
        elif r.top_rerank_score is not None and r.top_rerank_score < threshold and not r.graph.passages:
            answerable, answer, reason = False, NO_ANSWER, "low_retrieval_confidence"
        else:
            t0 = time.perf_counter()
            try:
                gen = self.generator.generate(question, r.passages, r.path_lines, r.graph.used and not r.graph.truncated)
            except GenerationError as e:
                # Fail safe: show the retrieved passages instead of an error page or an unverified answer.
                warnings.append(f"{e}; returned passages without a synthesised answer")
                gen = self.extractive.generate(question, r.passages, r.path_lines, False)
            gen_ms = (time.perf_counter() - t0) * 1000
            warnings += gen.warnings
            generator_name, model = gen.generator, gen.model
            usage = {"input_tokens": gen.input_tokens, "output_tokens": gen.output_tokens, "cost_usd": gen.cost_usd}
            citations, dropped = validate_citations(gen.draft, r.passages)
            if dropped:
                warnings.append(f"{dropped} citation(s) failed validation and were removed")
            answerable, answer, reason = gen.draft.answerable, gen.draft.answer, None
            if not answerable:
                citations, reason = [], "model_abstained"
            elif not citations:
                answerable, answer, reason = False, NO_ANSWER, "no_valid_citation"

        by_id = {p.chunk_id: p for p in r.passages}
        total_ms = (time.perf_counter() - started) * 1000
        result = {
            "trace_id": trace_id, "question": question, "role": role, "variant": r.variant,
            "route": "graph+hybrid" if r.graph.used else ("dense" if r.variant == "dense" else "hybrid"),
            "answerable": answerable, "answer": answer, "abstain_reason": reason,
            "citations": [{"source_id": c.source_id, "doc_id": by_id[c.source_id].doc_id, "title": by_id[c.source_id].title, "quote": c.quote} for c in citations],
            "graph": {"used": r.graph.used, "reason": r.graph.reason, "intents": r.graph.intents,
                      "entities": [self.retriever.graph.nodes[s]["name"] for s in r.graph.seeds],
                      "paths": r.path_lines, "truncated": r.graph.truncated},
            "passages": [{"chunk_id": p.chunk_id, "doc_id": p.doc_id, "title": p.title, "sources": p.sources,
                          "rerank_score": None if p.rerank_score is None else round(p.rerank_score, 3), "text": p.text} for p in r.passages],
            "generator": generator_name, "model": model, "usage": usage, "context_tokens_estimate": r.context_tokens,
            "timings_ms": {**r.timings_ms, "retrieval": r.timings_ms["total"], "generation": round(gen_ms, 1), "total": round(total_ms + (r.timings_ms["total"] if retrieved else 0), 1)},
            "warnings": warnings,
        }
        self._trace(result)
        return result

    def _trace(self, result: dict) -> None:
        """One JSON line per request. The question text is hashed unless EKIE_LOG_QUESTIONS=1."""
        record = {
            "ts": datetime.now(timezone.utc).isoformat(timespec="milliseconds"), "trace_id": result["trace_id"],
            "role": result["role"], "variant": result["variant"], "route": result["route"],
            "question_sha256": hashlib.sha256(result["question"].encode()).hexdigest()[:16], "question_chars": len(result["question"]),
            "passages": [p["chunk_id"] for p in result["passages"]], "graph_entities": result["graph"]["entities"],
            "answerable": result["answerable"], "abstain_reason": result["abstain_reason"],
            "citations": [c["source_id"] for c in result["citations"]], "generator": result["generator"], "model": result["model"],
            "embedding_model": self.s.models.embedding, "reranker": self.s.models.reranker,
            "usage": result["usage"], "timings_ms": result["timings_ms"], "warnings": result["warnings"],
        }
        if os.environ.get("EKIE_LOG_QUESTIONS") == "1":
            record["question"] = result["question"]
        self.s.paths.logs.mkdir(parents=True, exist_ok=True)
        with self._log_lock, open(self.s.paths.logs / "traces.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, ensure_ascii=False) + "\n")

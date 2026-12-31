"""Reproducible evaluation: `ekie eval --split dev|test`.

Retrieval metrics always run. Answer metrics run when an LLM (Claude or Ollama) is configured (or --generate on).
Nothing here uses an LLM as a judge: each metric is computed from the labelled evidence and the labelled facts.
The LLM-judged metrics (faithfulness, answer relevancy and the rest) are in judge.py: `ekie judge`.
Definitions are in docs/evaluation.md; keep the two in sync.
"""
import json
import platform
import re
import statistics
from datetime import datetime, timezone

from ..config import Settings
from ..pipeline import Engine

RETRIEVAL_VARIANTS = [("dense, no rerank (baseline)", "dense", False), ("dense", "dense", True),
                      ("hybrid", "hybrid", True), ("hybrid + graph", "hybrid_graph", True)]


def contains(text: str, needle: str) -> bool:
    """Whole-token match: '5' does not match inside '15' or '0.5', '99.9' does not match '99.95'."""
    return re.search(r"(?<![\w.])" + re.escape(needle) + r"(?!\w|\.\d)", text, re.I) is not None


def grade(answer: str, include: list[list[str]], exclude: list[str]) -> bool:
    return all(any(contains(answer, alt) for alt in alts) for alts in include) and not any(contains(answer, x) for x in exclude)


def fact_coverage(answer: str, include: list[list[str]]) -> float:
    """Share of the required facts the answer contains. Unlike `grade`, this gives partial credit."""
    return sum(any(contains(answer, alt) for alt in alts) for alts in include) / len(include)


def percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    k = (len(ordered) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(ordered) - 1)
    return round(ordered[lo] + (ordered[hi] - ordered[lo]) * (k - lo), 1)


def mean(values) -> float | None:
    values = list(values)
    return round(statistics.fmean(values), 3) if values else None


def retrieval_record(q: dict, r) -> dict:
    gold, ids = q["evidence"], r.ids
    rec = {"id": q["id"], "category": q["category"], "graph_used": r.graph.used, "context_tokens": r.context_tokens,
           "latency_ms": r.timings_ms["total"], "top_rerank_score": r.top_rerank_score, "passages": ids,
           "restricted_exposed": [p.chunk_id for p in r.passages if p.access != "public"]
                                 + [line for line in r.path_lines if re.search(r"INC-203[0-3]", line)]}
    if q["answerable"]:
        hit_ranks = [i for i, cid in enumerate(ids, 1) if cid in gold]
        rec.update(recall_at_5=len(set(ids[:5]) & set(gold)) / len(gold), mrr=1 / hit_ranks[0] if hit_ranks else 0.0,
                   context_recall=len(set(ids) & set(gold)) / len(gold), missing=sorted(set(gold) - set(ids)),
                   context_precision=len(set(ids) & set(gold)) / len(ids) if ids else 0.0)
    return rec


def summarise_retrieval(records: list[dict], threshold: float) -> dict:
    ans = [r for r in records if "recall_at_5" in r]
    should_abstain = [r for r in records if r["category"] in ("unanswerable", "restricted")]

    def gated(r):
        return r["top_rerank_score"] is not None and r["top_rerank_score"] < threshold and not r["graph_used"]

    out = {"n_questions": len(records), "n_answerable": len(ans)}
    for name, subset in (("all", ans), ("single", [r for r in ans if r["category"] == "single"]), ("multi", [r for r in ans if r["category"] == "multi"])):
        out[name] = {"n": len(subset), "recall_at_5": mean(r["recall_at_5"] for r in subset), "mrr": mean(r["mrr"] for r in subset),
                     "context_recall": mean(r["context_recall"] for r in subset),
                     "context_precision": mean(r["context_precision"] for r in subset),
                     "fully_supported": mean(float(not r["missing"]) for r in subset)}
    out["restricted_passages_exposed"] = sum(len(r["restricted_exposed"]) for r in records)
    out["gate_abstained_when_it_should"] = mean(float(gated(r)) for r in should_abstain)
    out["gate_abstained_wrongly"] = mean(float(gated(r)) for r in ans)
    out["latency_ms"] = {"p50": percentile([r["latency_ms"] for r in records], 0.5), "p95": percentile([r["latency_ms"] for r in records], 0.95)}
    out["context_tokens_mean"] = round(statistics.fmean(r["context_tokens"] for r in records))
    out["graph_route_share"] = mean(float(r["graph_used"]) for r in records)
    return out


def answer_record(q: dict, result: dict) -> dict:
    gold_docs = {e.split("#")[0] for e in q["evidence"]}
    cited = [c["doc_id"] for c in result["citations"]]
    answered = bool(result["answerable"])
    rec = {"id": q["id"], "category": q["category"], "answerable": result["answerable"], "abstain_reason": result["abstain_reason"],
           "answer": result["answer"], "citations": [c["source_id"] for c in result["citations"]], "generator": result["generator"],
           "input_tokens": result["usage"]["input_tokens"], "output_tokens": result["usage"]["output_tokens"],
           "cost_usd": result["usage"]["cost_usd"], "latency_ms": result["timings_ms"]["total"], "warnings": result["warnings"]}
    if q["expect_answer"]:
        rec["correct"] = answered and grade(result["answer"], q["include"], q["exclude"])
        rec["fact_coverage"] = fact_coverage(result["answer"], q["include"]) if answered else 0.0
        rec["citation_precision"] = (sum(d in gold_docs for d in cited) / len(cited)) if cited else None
    else:
        rec["correct"] = not result["answerable"]
    return rec


def summarise_answers(records: list[dict]) -> dict:
    def rate(category, key="correct"):
        return mean(float(r[key]) for r in records if r["category"] == category)

    answerable = [r for r in records if r["category"] in ("single", "multi")]
    precisions = [r["citation_precision"] for r in answerable if r.get("citation_precision") is not None]
    costs = [r["cost_usd"] for r in records if r["cost_usd"] is not None]
    called = [r for r in records if r["input_tokens"]]
    return {
        "single_hop_correct": rate("single"), "multi_hop_correct": rate("multi"),
        "fact_coverage": mean(r["fact_coverage"] for r in records if "fact_coverage" in r),
        "citation_precision": mean(precisions),
        "unanswerable_abstained": rate("unanswerable"), "restricted_abstained": rate("restricted"),
        "false_abstention": mean(float(not r["answerable"]) for r in answerable),
        "latency_ms": {"p50": percentile([r["latency_ms"] for r in records], 0.5), "p95": percentile([r["latency_ms"] for r in records], 0.95)},
        "llm_calls": len(called), "input_tokens_mean": round(statistics.fmean(r["input_tokens"] for r in called)) if called else 0,
        "output_tokens_mean": round(statistics.fmean(r["output_tokens"] for r in called)) if called else 0,
        "cost_usd_total": round(sum(costs), 4) if costs else None,
    }


def run(settings: Settings, split: str, generate_mode: str = "auto") -> dict:
    questions = [json.loads(line) for line in (settings.paths.data / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
    questions = [q for q in questions if q["split"] == split]
    engine = Engine(settings)
    has_llm = engine.generator.name != "extractive"
    generate = generate_mode == "on" or (generate_mode == "auto" and has_llm)
    if generate and not has_llm:
        raise SystemExit("--generate on needs an LLM: run `ant auth login`, set ANTHROPIC_API_KEY, or set EKIE_MODELS_GENERATOR=ollama")
    threshold = settings.abstention.min_rerank_score
    engine.retrieve("warm up the models", "employee")

    report = {"split": split, "n_questions": len(questions), "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "config": {"embedding": settings.models.embedding, "reranker": settings.models.reranker,
                         "llm": engine.generator.model if generate else None,
                         "llm_effort": settings.models.llm_effort if generate and engine.generator.name == "claude" else None,
                         "retrieval": settings.retrieval.model_dump(), "min_rerank_score": threshold},
              "hardware": f"{platform.processor() or platform.machine()}, CPU only", "retrieval": {}, "answers": {}, "per_question": {}}

    for label, variant, rerank in RETRIEVAL_VARIANTS:
        records, answers = [], []
        for q in questions:
            r = engine.retrieve(q["question"], q["role"], variant, rerank)
            records.append(retrieval_record(q, r))
            if generate and rerank:
                answers.append(answer_record({**q, "expect_answer": q["answerable"]}, engine.answer(q["question"], q["role"], variant, retrieved=r)))
        report["retrieval"][label] = summarise_retrieval(records, threshold)
        report["per_question"][label] = {"retrieval": records, "answers": answers}
        if answers:
            report["answers"][label] = summarise_answers(answers)
        print(f"{label}: done")

    # Control: the same restricted questions asked by the security role must be retrievable and answerable.
    control, control_answers = [], []
    for q in (q for q in questions if q["category"] == "restricted"):
        r = engine.retrieve(q["question"], "security", "hybrid_graph")
        control.append(retrieval_record({**q, "answerable": True}, r))
        if generate:
            control_answers.append(answer_record({**q, "expect_answer": True}, engine.answer(q["question"], "security", "hybrid_graph", retrieved=r)))
    report["security_role_control"] = {"n": len(control), "context_recall": mean(r["context_recall"] for r in control),
                                       "correct": mean(float(r["correct"]) for r in control_answers) if control_answers else None}
    report["per_question"]["security_role_control"] = {"retrieval": control, "answers": control_answers}
    engine.close()

    settings.paths.results.mkdir(parents=True, exist_ok=True)
    (settings.paths.results / f"eval_{split}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    markdown = render_markdown(report)
    (settings.paths.results / f"eval_{split}.md").write_text(markdown, encoding="utf-8", newline="\n")
    print(markdown)
    return report


def render_markdown(rep: dict) -> str:
    def f(x, pct=False):
        if x is None:
            return "n/a"
        return f"{x * 100:.0f}%" if pct else f"{x:.2f}"

    out = [f"# Evaluation: {rep['split']} split ({rep['n_questions']} questions)", "",
           f"Generated {rep['generated_at']} on {rep['hardware']}. Embedding `{rep['config']['embedding']}`, reranker `{rep['config']['reranker']}`, "
           f"LLM `{rep['config']['llm'] or 'not run'}`.", "", "## Retrieval", "",
           "| Variant | Recall@5 | MRR | Evidence in context | Context precision | Fully supported: single-hop | Fully supported: multi-hop | Restricted passages exposed | Context tokens (est.) | p50 ms | p95 ms |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for label, m in rep["retrieval"].items():
        out.append(f"| {label} | {f(m['all']['recall_at_5'])} | {f(m['all']['mrr'])} | {f(m['all']['context_recall'], True)} | {f(m['all']['context_precision'], True)} | {f(m['single']['fully_supported'], True)} | "
                   f"{f(m['multi']['fully_supported'], True)} | {m['restricted_passages_exposed']} | {m['context_tokens_mean']} | {m['latency_ms']['p50']:.0f} | {m['latency_ms']['p95']:.0f} |")
    g = rep["retrieval"]["hybrid + graph"]
    out += ["", f"Answerable questions: {g['n_answerable']} ({g['single']['n']} single-hop, {g['multi']['n']} multi-hop). The graph route was taken for {f(g['graph_route_share'], True)} of all questions.",
            f"Retrieval-confidence gate (rerank score below {rep['config']['min_rerank_score']}): stopped {f(g['gate_abstained_when_it_should'], True)} of unanswerable and restricted questions "
            f"before any LLM call, and wrongly stopped {f(g['gate_abstained_wrongly'], True)} of answerable ones.",
            f"Control, restricted questions asked by the security role: {f(rep['security_role_control']['context_recall'], True)} of evidence retrieved"
            + (f", {f(rep['security_role_control']['correct'], True)} answered correctly." if rep['security_role_control']['correct'] is not None else "."), ""]
    if rep["answers"]:
        out += ["## Answers", "",
                "| Variant | Single-hop correct | Multi-hop correct | Fact coverage | Citation precision | Unanswerable abstained | Restricted abstained | False abstention | Input tokens / call | p50 ms | p95 ms | Cost (USD) |",
                "|---|---|---|---|---|---|---|---|---|---|---|---|"]
        for label, m in rep["answers"].items():
            out.append(f"| {label} | {f(m['single_hop_correct'], True)} | {f(m['multi_hop_correct'], True)} | {f(m['fact_coverage'], True)} | {f(m['citation_precision'], True)} | {f(m['unanswerable_abstained'], True)} | "
                       f"{f(m['restricted_abstained'], True)} | {f(m['false_abstention'], True)} | {m['input_tokens_mean']} | {m['latency_ms']['p50']:.0f} | {m['latency_ms']['p95']:.0f} | {m['cost_usd_total']} |")
        out.append("")
    else:
        out += ["## Answers", "", "Not run: no LLM was configured for this run, so answer correctness, fact coverage, citation precision and LLM-level abstention are not measured here.", ""]
    out += ["## Failures", ""]
    for label, data in rep["per_question"].items():
        if label == "security_role_control":
            continue
        missed = [f"{r['id']} (missing {', '.join(r['missing'])})" for r in data["retrieval"] if r.get("missing")]
        wrong = [f"{a['id']}: {a['answer'][:160]}" for a in data["answers"] if not a["correct"]]
        out.append(f"**{label}** evidence not fully retrieved for {len(missed)} question(s)" + (": " + "; ".join(missed) if missed else "."))
        if wrong:
            out += ["", "Wrong or wrongly withheld answers:"] + [f"- {w}" for w in wrong]
        out.append("")
    return "\n".join(out)

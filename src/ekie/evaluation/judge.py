"""LLM-judged evaluation with DeepEval: `ekie judge --split dev`.

`ekie eval` checks answers against labels with plain string matching. This module adds the checks that need a
reader: an LLM judge scores each case from 0 to 1, in four tiers, so a low score points at one component.

  retriever    contextual recall, contextual precision            retrieved passages against the reference answer
  generator    faithfulness, answer relevancy                     generator run on the labelled evidence, so a low
                                                                  score cannot be blamed on retrieval
  pipeline     contextual relevancy, faithfulness, answer relevancy   the RAG triad on the live pipeline
  application  correctness, completeness                          G-Eval against the reference answer

Definitions are in docs/evaluation.md; keep the two in sync. DeepEval is an optional dependency: `uv sync --group judge`.
"""
import json
import os
import statistics
import time
from datetime import datetime, timezone

from ..config import Settings
from ..generate import GenerationError
from ..pipeline import Engine
from ..retrieval import Passage

TIERS = ("retriever", "generator", "pipeline", "application")
NOT_GENERATED = "(generator not evaluated in this run)"
ASKS = {
    "contextual_recall": "Do the retrieved passages contain everything the reference answer needs?",
    "contextual_precision": "Are the passages that matter ranked above the ones that do not?",
    "contextual_relevancy": "How much of the retrieved text is relevant to the question?",
    "faithfulness": "Is every claim in the answer supported by the passages it was given? (groundedness)",
    "answer_relevancy": "Does the answer address the question that was asked?",
    "correctness": "Do the facts in the answer agree with the reference answer?",
    "completeness": "Does the answer cover every fact in the reference answer?",
}


def reference_answer(q: dict) -> str:
    """The questions are labelled with the facts a correct answer must state, not with a full sentence."""
    return "The correct answer is: " + "; ".join(alts[0] for alts in q["include"]) + "."


def check_ollama(url: str, model: str) -> None:
    import httpx

    try:
        tags = httpx.get(url.rstrip("/") + "/api/tags", timeout=5).json()
    except (httpx.TransportError, ValueError) as e:
        raise SystemExit(f"the judge needs Ollama, and it could not be reached at {url} (is it running?)") from e
    names = {m.get("name", "") for m in tags.get("models", [])}
    if model not in names and f"{model}:latest" not in names:
        raise SystemExit(f"Ollama does not have the judge model {model}; run `ollama pull {model}`")


def build_judge(settings: Settings):
    os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")   # scores and questions stay on this machine
    os.environ.setdefault("DEEPEVAL_PER_ATTEMPT_TIMEOUT_SECONDS_OVERRIDE", str(settings.judge.timeout_seconds))
    try:
        from deepeval.models import AnthropicModel, OllamaModel
    except ImportError as e:
        raise SystemExit("`ekie judge` needs DeepEval: run `uv sync --group judge`") from e
    j = settings.judge
    if j.provider == "ollama":
        check_ollama(settings.models.ollama_url, j.model)
        # The same context window as the generator: Ollama reloads a model whenever the window changes.
        return OllamaModel(model=j.model, base_url=settings.models.ollama_url, temperature=0, generation_kwargs={"num_ctx": settings.models.ollama_num_ctx, "num_predict": j.max_output_tokens,
                                              "repeat_penalty": j.repeat_penalty, "repeat_last_n": 256})
    if j.provider == "claude":
        return AnthropicModel(model=j.model)
    raise SystemExit(f"unknown judge provider: {j.provider} (use ollama or claude)")


def build_metrics(judge, threshold: float) -> dict[str, list[tuple]]:
    from deepeval.metrics import (
        AnswerRelevancyMetric,
        ContextualPrecisionMetric,
        ContextualRecallMetric,
        ContextualRelevancyMetric,
        FaithfulnessMetric,
        GEval,
    )
    from deepeval.metrics.g_eval import Rubric
    from deepeval.test_case import SingleTurnParams as P

    # One call at a time: a local model answers one request at a time anyway, and the order stays readable.
    opts = dict(threshold=threshold, model=judge, include_reason=True, async_mode=False)
    geval = dict(threshold=threshold, model=judge, async_mode=False, evaluation_params=[P.INPUT, P.ACTUAL_OUTPUT, P.EXPECTED_OUTPUT])
    correctness = GEval(name="Correctness", evaluation_steps=[
        "Compare the facts stated in the actual output with the facts in the expected output.",
        "A fact is wrong only if it contradicts the expected output. Judge truth, not coverage.",
        "Do not lower the score for a short answer, for a missing fact, or for extra correct detail such as the reasoning behind the answer.",
        "If the actual output says the information could not be found, give the lowest score, because the expected output shows that an answer exists.",
    ], rubric=[
        Rubric(score_range=(9, 10), expected_outcome="Every stated fact agrees with the expected output."),
        Rubric(score_range=(5, 8), expected_outcome="The stated facts mostly agree, with one minor inaccuracy."),
        Rubric(score_range=(0, 4), expected_outcome="A stated fact contradicts the expected output, or no answer is given."),
    ], **geval)
    completeness = GEval(name="Completeness", evaluation_steps=[
        "List the facts contained in the expected output.",
        "Count how many of those facts the actual output states.",
        "Lower the score for each expected fact that is missing from the actual output.",
        "Judge coverage only. Do not lower the score because a fact is stated wrongly or because extra information was added.",
    ], rubric=[
        Rubric(score_range=(9, 10), expected_outcome="States every fact in the expected output."),
        Rubric(score_range=(5, 8), expected_outcome="States the main facts but misses at least one."),
        Rubric(score_range=(0, 4), expected_outcome="Misses most of the facts in the expected output."),
    ], **geval)
    return {
        "retriever": [("contextual_recall", ContextualRecallMetric(**opts)), ("contextual_precision", ContextualPrecisionMetric(**opts))],
        "generator": [("faithfulness", FaithfulnessMetric(**opts)), ("answer_relevancy", AnswerRelevancyMetric(**opts))],
        "pipeline": [("contextual_relevancy", ContextualRelevancyMetric(**opts)), ("faithfulness", FaithfulnessMetric(**opts)),
                     ("answer_relevancy", AnswerRelevancyMetric(**opts))],
        "application": [("correctness", correctness), ("completeness", completeness)],
    }


def llm_test_case(**fields):
    from deepeval.test_case import LLMTestCase

    return LLMTestCase(**fields)


def build_cases(engine: Engine, questions: list[dict], tiers, variant: str | None, make_case) -> tuple[dict, dict, list[str]]:
    """Run the system once per question and turn its output into one test case per tier."""
    cases, answers, failures = {t: [] for t in tiers}, {}, []
    for q in questions:
        qid, question, reference = q["id"], q["question"], reference_answer(q)
        r = engine.retrieve(question, q["role"], variant)
        context = [p.text for p in r.passages]
        if "retriever" in tiers:
            cases["retriever"].append((qid, make_case(input=question, actual_output=NOT_GENERATED, expected_output=reference, retrieval_context=context)))
        if "generator" in tiers:
            gold = [engine.retriever.chunks[cid] for cid in q["evidence"]]
            passages = [Passage(c["chunk_id"], c["text"], c["doc_id"], c["title"], c["access"], ["labelled"]) for c in gold]
            try:
                answer = engine.generator.generate(question, passages, [], False).draft.answer
                cases["generator"].append((qid, make_case(input=question, actual_output=answer, retrieval_context=[c["text"] for c in gold])))
                answers.setdefault(qid, {})["on_labelled_evidence"] = answer
            except GenerationError as e:
                failures.append(f"{qid} (generator tier): {e}")
        if "pipeline" in tiers or "application" in tiers:
            result = engine.answer(question, q["role"], variant, retrieved=r)
            answers.setdefault(qid, {})["pipeline"] = result["answer"]
            if result["generator"] == "extractive" and engine.generator.name != "extractive":   # the LLM call failed and the pipeline fell back to raw passages
                failures.append(f"{qid} (pipeline): {'; '.join(result['warnings'])}")
                continue
            # The generator also reads the relationship paths, so a claim taken from them is a supported claim.
            seen = context + (["Relationship paths:\n" + "\n".join(r.path_lines)] if r.path_lines else [])
            if "pipeline" in tiers:
                cases["pipeline"].append((qid, make_case(input=question, actual_output=result["answer"], retrieval_context=seen)))
            if "application" in tiers:
                cases["application"].append((qid, make_case(input=question, actual_output=result["answer"], expected_output=reference)))
    return cases, answers, failures


def judge_cases(cases: dict, metrics: dict, log=print, checkpoint=None) -> dict[str, list[dict]]:
    """`checkpoint` is a file that gets one line per finished score, so a run that stops can carry on where it was."""
    saved = {}
    if checkpoint is not None and checkpoint.exists():
        for line in checkpoint.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            saved[rec["tier"], rec["id"], rec["metric"]] = rec
    total = sum(len(cases[t]) * len(metrics[t]) for t in cases)
    records, done = {t: [] for t in cases}, 0
    for tier, tier_cases in cases.items():
        for qid, case in tier_cases:
            for key, metric in metrics[tier]:
                done += 1
                if (tier, qid, key) in saved:
                    records[tier].append({k: v for k, v in saved[tier, qid, key].items() if k != "tier"})
                    continue
                started = time.perf_counter()
                try:
                    metric.measure(case, _show_indicator=False)
                    rec = {"score": round(float(metric.score), 3), "passed": bool(metric.is_successful()), "reason": metric.reason}
                except Exception as e:   # a small judge model sometimes returns output DeepEval cannot parse: record it and carry on
                    rec = {"score": None, "passed": False, "error": f"{type(e).__name__}: {e}"[:300]}
                record = {"id": qid, "metric": key, "seconds": round(time.perf_counter() - started, 1), **rec}
                records[tier].append(record)
                if checkpoint is not None:
                    with open(checkpoint, "a", encoding="utf-8") as fh:
                        fh.write(json.dumps({"tier": tier, **record}, ensure_ascii=False) + "\n")
                log(f"[{done}/{total}] {tier} {key} {qid}: {rec['score'] if rec['score'] is not None else 'judge error'}")
    return records


def summarise(records: dict[str, list[dict]]) -> dict:
    """Per metric, never pooled: a drop in one metric must not hide behind the others."""
    out = {}
    for tier, recs in records.items():
        out[tier] = {}
        for key in dict.fromkeys(r["metric"] for r in recs):
            mine = [r for r in recs if r["metric"] == key]
            scores = [r["score"] for r in mine if r["score"] is not None]
            out[tier][key] = {"n": len(mine), "judge_errors": len(mine) - len(scores),
                              "pass_rate": round(sum(r["passed"] for r in mine) / len(mine), 3),
                              "avg_score": round(statistics.fmean(scores), 3) if scores else None,
                              "min_score": min(scores) if scores else None, "max_score": max(scores) if scores else None}
    return out


def run_judge(settings: Settings, split: str, tiers=TIERS, limit: int | None = None, variant: str | None = None,
              engine: Engine | None = None, metrics: dict | None = None, make_case=None) -> dict:
    questions = [json.loads(line) for line in (settings.paths.data / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
    questions = [q for q in questions if q["split"] == split and q["answerable"]][:limit]   # only these have a reference answer
    if metrics is None:   # build the judge first, so a missing package or model fails before the slow part
        metrics, make_case = build_metrics(build_judge(settings), settings.judge.threshold), llm_test_case
    owned = engine is None
    engine = engine or Engine(settings)
    cases, answers, failures = build_cases(engine, questions, tiers, variant, make_case)
    print(f"{len(questions)} questions, judging with {settings.judge.model}. A local judge takes several seconds per line.")
    settings.paths.results.mkdir(parents=True, exist_ok=True)
    checkpoint = settings.paths.results / f"judge_{split}.progress.jsonl"
    if checkpoint.exists():
        print(f"carrying on from {checkpoint.name}; delete that file to start again")
    records = judge_cases(cases, metrics, checkpoint=checkpoint)
    report = {"split": split, "n_questions": len(questions), "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
              "judge": settings.judge.model_dump(),
              "generator": {"name": engine.generator.name, "model": getattr(engine.generator, "model", None)} if set(tiers) - {"retriever"} else None,
              "variant": variant or settings.retrieval.variant, "summary": summarise(records), "generation_failures": failures,
              "per_case": records, "answers": answers}
    if owned:
        engine.close()

    (settings.paths.results / f"judge_{split}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8", newline="\n")
    markdown = render_markdown(report)
    (settings.paths.results / f"judge_{split}.md").write_text(markdown, encoding="utf-8", newline="\n")
    checkpoint.unlink(missing_ok=True)
    print(markdown)
    return report


def render_markdown(rep: dict) -> str:
    def f(x, pct=False):
        if x is None:
            return "n/a"
        return f"{x * 100:.0f}%" if pct else f"{x:.2f}"

    j, g = rep["judge"], rep["generator"]
    if not g:
        writer = "no answers written (retriever tier only)"
    elif g["name"] == "extractive":
        writer = "answers are the two highest-ranked passages word for word (`extractive`, no LLM)"
    else:
        writer = f"answers written by `{g['model'] or g['name']}`"
    out = [f"# LLM-judged evaluation: {rep['split']} split ({rep['n_questions']} answerable questions)", "",
           f"Generated {rep['generated_at']}. Retrieval `{rep['variant']}`, {writer}, "
           f"judged by `{j['model']}` ({j['provider']}) with DeepEval. A case passes a metric at a score of {j['threshold']} or more.", "",
           "| Tier | Metric | What the judge is asked | Cases | Pass rate | Average | Lowest | Highest | Judge errors |",
           "|---|---|---|---|---|---|---|---|---|"]
    for tier, metrics in rep["summary"].items():
        for key, m in metrics.items():
            out.append(f"| {tier} | {key.replace('_', ' ')} | {ASKS[key]} | {m['n']} | {f(m['pass_rate'], True)} | {f(m['avg_score'])} | "
                       f"{f(m['min_score'])} | {f(m['max_score'])} | {m['judge_errors']} |")
    out.append("")
    if rep["generation_failures"]:
        out += ["Not judged, because no answer was written:", ""] + [f"- {x}" for x in rep["generation_failures"]] + [""]
    out += ["## Cases below the threshold", ""]
    failed = [(tier, r) for tier, recs in rep["per_case"].items() for r in recs if not r["passed"]]
    for tier, r in failed:
        why = r.get("error") or r.get("reason") or ""
        out.append(f"- **{tier} / {r['metric'].replace('_', ' ')} / {r['id']}** ({f(r['score'])}): {' '.join(str(why).split())[:300]}")
    if not failed:
        out.append("None.")
    out.append("")
    return "\n".join(out)

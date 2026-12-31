"""The LLM-judged evaluation, with stand-ins for the judge and the generator so nothing here needs DeepEval or a model."""
import json

import httpx
import pytest

from ekie.evaluation import judge
from ekie.evaluation.run import fact_coverage, retrieval_record
from ekie.generate import Citation, Draft, Generation, GenerationError
from ekie.pipeline import Engine


class FakeGenerator:
    name, model = "fake", "fake-1"

    def __init__(self, error=None):
        self.error, self.seen = error, []

    def generate(self, question, passages, path_lines, paths_complete):
        if self.error:
            raise self.error
        self.seen.append([p.chunk_id for p in passages])
        return Generation(Draft(answerable=True, answer="The Storefront team.", citations=[Citation(source_id=passages[0].chunk_id, quote=passages[0].text.split("\n", 1)[-1])]), self.name, self.model)


class FakeMetric:
    """Scores 1.0, or a fixed score, and can refuse one question the way a judge with malformed output does."""

    def __init__(self, score=1.0, breaks_on=None):
        self.fixed, self.breaks_on = score, breaks_on

    def measure(self, case, _show_indicator=True):
        if self.breaks_on and self.breaks_on in case["input"]:
            raise ValueError("judge returned invalid JSON")
        self.score, self.reason = self.fixed, "because"

    def is_successful(self):
        return self.score >= 0.7


def fake_metrics(**overrides):
    names = {"retriever": ["contextual_recall", "contextual_precision"], "generator": ["faithfulness", "answer_relevancy"],
             "pipeline": ["contextual_relevancy", "faithfulness", "answer_relevancy"], "application": ["correctness", "completeness"]}
    return {tier: [(key, overrides.get(key) or FakeMetric()) for key in keys] for tier, keys in names.items()}


def case(**fields):
    return fields


def with_generator(engine, generator):
    clone = Engine.__new__(Engine)
    clone.__dict__.update(engine.__dict__)
    clone.generator = generator
    return clone


OWNER = {"id": "s10", "question": "Which team owns search-api?", "include": [["Storefront"]], "exclude": [], "evidence": ["OWN-search-api#full"],
         "category": "single", "role": "employee", "answerable": True, "split": "dev"}


def test_each_tier_gets_the_inputs_its_metrics_read(engine):
    generator = FakeGenerator()
    cases, answers, failures = judge.build_cases(with_generator(engine, generator), [OWNER], judge.TIERS, None, case)
    retriever, isolated, pipeline, application = (cases[t][0][1] for t in judge.TIERS)
    gold = engine.retriever.chunks["OWN-search-api#full"]["text"]

    assert retriever["expected_output"] == "The correct answer is: Storefront." and retriever["actual_output"] == judge.NOT_GENERATED
    assert gold in retriever["retrieval_context"]
    # Generator tier: only the labelled evidence goes in, so retrieval cannot be blamed for a low score.
    assert isolated["retrieval_context"] == [gold] and generator.seen[0] == ["OWN-search-api#full"]
    # Pipeline tier: what the generator saw, including the relationship paths. No reference answer: the triad does not use one.
    assert pipeline["retrieval_context"][-1].startswith("Relationship paths:\n") and "expected_output" not in pipeline
    assert application == {"input": OWNER["question"], "actual_output": "The Storefront team.", "expected_output": "The correct answer is: Storefront."}
    assert answers["s10"] == {"on_labelled_evidence": "The Storefront team.", "pipeline": "The Storefront team."} and not failures


def test_a_failed_generation_is_reported_not_judged(engine):
    cases, _, failures = judge.build_cases(with_generator(engine, FakeGenerator(GenerationError("Ollama could not be reached"))), [OWNER], judge.TIERS, None, case)
    assert len(cases["retriever"]) == 1 and not cases["generator"] and not cases["pipeline"] and not cases["application"]
    assert len(failures) == 2 and all("Ollama could not be reached" in f for f in failures)


def test_run_writes_a_per_metric_report(engine, settings):
    metrics = fake_metrics(faithfulness=FakeMetric(0.5), correctness=FakeMetric(breaks_on="INC-2021"))
    report = judge.run_judge(settings, "dev", limit=4, engine=with_generator(engine, FakeGenerator()), metrics=metrics, make_case=case)

    assert report["n_questions"] == 4 and report["generator"] == {"name": "fake", "model": "fake-1"} and report["variant"] == "hybrid_graph"
    summary = report["summary"]
    assert summary["retriever"]["contextual_recall"] == {"n": 4, "judge_errors": 0, "pass_rate": 1.0, "avg_score": 1.0, "min_score": 1.0, "max_score": 1.0}
    assert summary["pipeline"]["faithfulness"]["pass_rate"] == 0.0 and summary["pipeline"]["faithfulness"]["avg_score"] == 0.5
    # One judge error is recorded and counted as a failed case; it does not stop the run or enter the average.
    assert summary["application"]["correctness"] == {"n": 4, "judge_errors": 1, "pass_rate": 0.75, "avg_score": 1.0, "min_score": 1.0, "max_score": 1.0}
    saved = json.loads((settings.paths.results / "judge_dev.json").read_text(encoding="utf-8"))
    assert saved["summary"] == summary and len(saved["per_case"]["pipeline"]) == 12
    markdown = (settings.paths.results / "judge_dev.md").read_text(encoding="utf-8")
    assert "| pipeline | faithfulness |" in markdown and "judge returned invalid JSON" in markdown


def test_extractive_answers_are_judged_too(engine, settings):
    report = judge.run_judge(settings, "dev", limit=2, engine=engine, metrics=fake_metrics(), make_case=case)
    assert report["generator"]["name"] == "extractive" and not report["generation_failures"]
    assert report["summary"]["application"]["correctness"]["n"] == 2 and report["summary"]["generator"]["faithfulness"]["n"] == 2
    assert "no LLM" in (settings.paths.results / "judge_dev.md").read_text(encoding="utf-8")
    report = judge.run_judge(settings, "dev", tiers=("retriever",), limit=2, engine=engine, metrics=fake_metrics(), make_case=case)
    assert list(report["summary"]) == ["retriever"] and report["generator"] is None


def test_a_stopped_run_carries_on_from_its_checkpoint(engine, settings):
    class Counting(FakeMetric):
        calls = 0

        def measure(self, case, _show_indicator=True):
            Counting.calls += 1
            if self.breaks_on and Counting.calls > 3:
                raise KeyboardInterrupt
            super().measure(case)

    def metrics(stops):
        return {"retriever": [("contextual_recall", Counting(breaks_on="x" if stops else None)), ("contextual_precision", Counting())]}

    with pytest.raises(KeyboardInterrupt):
        judge.run_judge(settings, "dev", tiers=("retriever",), limit=3, engine=engine, metrics=metrics(True), make_case=case)
    progress = settings.paths.results / "judge_dev.progress.jsonl"
    assert len(progress.read_text(encoding="utf-8").splitlines()) == 4
    Counting.calls = 0
    report = judge.run_judge(settings, "dev", tiers=("retriever",), limit=3, engine=engine, metrics=metrics(False), make_case=case)
    assert Counting.calls == 2 and report["summary"]["retriever"]["contextual_precision"]["n"] == 3 and not progress.exists()


def test_missing_ollama_or_model_is_explained(monkeypatch):
    def refused(url, timeout):
        raise httpx.ConnectError("refused")

    monkeypatch.setattr(httpx, "get", refused)
    with pytest.raises(SystemExit, match="could not be reached at http://localhost:11434"):
        judge.check_ollama("http://localhost:11434", "llama3.2:3b")
    monkeypatch.setattr(httpx, "get", lambda url, timeout: httpx.Response(200, json={"models": [{"name": "mistral:latest"}]}))
    with pytest.raises(SystemExit, match="ollama pull llama3.2:3b"):
        judge.check_ollama("http://localhost:11434", "llama3.2:3b")
    judge.check_ollama("http://localhost:11434", "mistral")


def test_label_based_additions(engine):
    assert fact_coverage("Amara Nwosu approves.", [["Amara Nwosu"], ["Ingrid Solberg"]]) == 0.5
    assert fact_coverage("Identity and Access, and Growth.", [["Identity & Access", "Identity and Access"], ["Growth"]]) == 1.0
    record = retrieval_record(OWNER, engine.retrieve(OWNER["question"], "employee"))
    assert record["context_precision"] == pytest.approx(1 / len(record["passages"])) and record["context_recall"] == 1.0

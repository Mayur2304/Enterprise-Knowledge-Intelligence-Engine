import json
import re

import httpx
import pytest

from conftest import HashEmbedder, OverlapReranker
from ekie.evaluation.run import contains, grade
from ekie.generate import Citation, Draft, Generation, GenerationError, OllamaGenerator, validate_citations
from ekie.pipeline import NO_ANSWER, Engine
from ekie.retrieval import Passage

QUESTION = "Which team owns search-api?"


class FakeGenerator:
    name = "fake"

    def __init__(self, draft=None, error=None):
        self.draft, self.error, self.calls = draft, error, 0

    def generate(self, question, passages, path_lines, paths_complete):
        self.calls += 1
        if self.error:
            raise self.error
        return Generation(self.draft, self.name)


def with_generator(engine, generator, reranker=None):
    clone = Engine.__new__(Engine)
    clone.__dict__.update(engine.__dict__)
    clone.generator = generator
    return clone


def test_citation_validation():
    passages = [Passage("OWN-search-api#full", "search-api ownership record\nOwnership: search-api is owned by the Storefront team.", "OWN-search-api", "t", "public", ["dense"])]
    draft = Draft(answerable=True, answer="Storefront", citations=[
        Citation(source_id="OWN-search-api#full", quote="search-api is owned by the  Storefront team."),   # fine, whitespace differs
        Citation(source_id="OWN-search-api#full", quote="search-api is owned by the Growth team"),        # quote not in passage
        Citation(source_id="OWN-made-up#full", quote="search-api is owned by the Storefront team")])      # passage was never supplied
    valid, dropped = validate_citations(draft, passages)
    assert [c.source_id for c in valid] == ["OWN-search-api#full"] and dropped == 2


def test_answer_with_valid_citation_is_returned(engine):
    draft = Draft(answerable=True, answer="The Storefront team.", citations=[Citation(source_id="OWN-search-api#full", quote="search-api is owned by the Storefront team")])
    result = with_generator(engine, FakeGenerator(draft)).answer(QUESTION, "employee")
    assert result["answerable"] and result["citations"][0]["doc_id"] == "OWN-search-api" and result["route"] == "graph+hybrid"
    assert any("Storefront -OWNS-> search-api" in p for p in result["graph"]["paths"])


def test_answer_without_valid_citation_is_withheld(engine):
    draft = Draft(answerable=True, answer="The Growth team.", citations=[Citation(source_id="OWN-search-api#full", quote="owned by the Growth team")])
    result = with_generator(engine, FakeGenerator(draft)).answer(QUESTION, "employee")
    assert not result["answerable"] and result["answer"] == NO_ANSWER and result["abstain_reason"] == "no_valid_citation"


def test_llm_failure_degrades_to_passages(engine):
    result = with_generator(engine, FakeGenerator(error=GenerationError("LLM could not be reached"))).answer(QUESTION, "employee")
    assert result["generator"] == "extractive" and any("LLM could not be reached" in w for w in result["warnings"])
    assert result["citations"] and result["passages"]


def test_low_confidence_skips_the_llm(engine):
    class Dismissive:
        def score(self, query, texts):
            return [-10.0] * len(texts)

    clone = with_generator(engine, FakeGenerator(Draft(answerable=True, answer="x", citations=[])))
    clone.retriever = type(engine.retriever).__new__(type(engine.retriever))
    clone.retriever.__dict__.update(engine.retriever.__dict__)
    clone.retriever.reranker = Dismissive()
    result = clone.answer("What is the monthly cloud spend?", "employee")
    assert not result["answerable"] and result["abstain_reason"] == "low_retrieval_confidence" and clone.generator.calls == 0


PASSAGE = Passage("OWN-search-api#full", "search-api ownership record\nOwnership: search-api is owned by the Storefront team.", "OWN-search-api", "t", "public", ["dense"])
GOOD = json.dumps({"answerable": True, "answer": "The Storefront team.", "citations": [{"source_id": "OWN-search-api#full", "quote": "search-api is owned by the Storefront team"}]})


def ollama(*replies):
    """An OllamaGenerator whose server is a script: each reply is (status, body), or an exception to raise."""
    queue, requests = list(replies), []

    def handler(request):
        requests.append(json.loads(request.content))
        reply = queue.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return httpx.Response(reply[0], json=reply[1])

    return OllamaGenerator("llama3.2:3b", "http://localhost:11434/", 4096, 5, transport=httpx.MockTransport(handler)), requests


def chat(content, prompt_tokens=1900, output_tokens=60):
    return 200, {"model": "llama3.2:3b", "message": {"role": "assistant", "content": content}, "done": True,
                 "prompt_eval_count": prompt_tokens, "eval_count": output_tokens}


def test_ollama_answer_is_parsed_and_its_citation_validates():
    generator, requests = ollama(chat(GOOD))
    gen = generator.generate(QUESTION, [PASSAGE], [], False)
    assert (gen.generator, gen.model, gen.input_tokens, gen.output_tokens, gen.cost_usd, gen.warnings) == ("ollama", "llama3.2:3b", 1900, 60, None, [])
    assert validate_citations(gen.draft, [PASSAGE]) == (gen.draft.citations, 0)
    sent = requests[0]
    assert sent["stream"] is False and sent["format"]["required"] == ["answerable", "answer", "citations"] and sent["options"]["num_ctx"] == 4096
    assert [m["role"] for m in sent["messages"]] == ["system", "user"] and '<passage id="OWN-search-api#full">' in sent["messages"][1]["content"]


def test_ollama_retries_once_when_the_output_is_not_valid():
    generator, requests = ollama(chat('{"answerable": true, "answer": "The Storef'), chat(GOOD))
    gen = generator.generate(QUESTION, [PASSAGE], [], False)
    assert gen.draft.answerable and len(requests) == 2 and gen.input_tokens == 3800

    generator, requests = ollama(chat("not json"), chat("still not json"))
    with pytest.raises(GenerationError, match="does not match the answer schema"):
        generator.generate(QUESTION, [PASSAGE], [], False)
    assert len(requests) == 2


def test_ollama_failures_are_reported_in_plain_words():
    cases = [(httpx.ConnectError("refused"), "could not be reached at http://localhost:11434 "),
             (httpx.ReadTimeout("slow"), "did not answer within 5 s"),
             ((404, {"error": "model 'llama3.2:3b' not found"}), "ollama pull llama3.2:3b"),
             ((500, {"error": "out of memory"}), "status 500")]
    for reply, message in cases:
        with pytest.raises(GenerationError, match=re.escape(message)):
            ollama(reply)[0].generate(QUESTION, [PASSAGE], [], False)


def test_ollama_warns_when_the_context_window_is_full():
    gen = ollama(chat(GOOD, prompt_tokens=4090, output_tokens=6))[0].generate(QUESTION, [PASSAGE], [], False)
    assert any("ollama_num_ctx" in w for w in gen.warnings)


def test_ollama_failure_degrades_to_passages(engine):
    result = with_generator(engine, ollama(httpx.ConnectError("refused"))[0]).answer(QUESTION, "employee")
    assert result["generator"] == "extractive" and any("Ollama could not be reached" in w for w in result["warnings"])


def test_generator_is_chosen_by_config(settings, qdrant, ingest_report):
    chosen = settings.model_copy(update={"models": settings.models.model_copy(update={"generator": "ollama"})})
    generator = Engine(chosen, HashEmbedder(), OverlapReranker(), client=qdrant).generator
    assert (generator.name, generator.model, generator.url) == ("ollama", "llama3.2:3b", "http://localhost:11434")


def test_grading_matches_whole_tokens():
    assert contains("recycle in batches of 5.", "5") and not contains("wait 15 minutes", "5") and not contains("ratio 0.5", "5")
    assert contains("target is 99.9 percent", "99.9") and not contains("target is 99.95 percent", "99.9")
    assert grade("Amara Nwosu approves.", [["Amara Nwosu"]], ["Rafael Ibarra"])
    assert not grade("Amara Nwosu and Rafael Ibarra.", [["Amara Nwosu"]], ["Rafael Ibarra"])
    assert grade("Identity and Access; Growth", [["Identity & Access", "Identity and Access"], ["Growth"]], [])

from ekie.evaluation.run import contains, grade
from ekie.generate import Citation, Draft, Generation, GenerationError, validate_citations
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


def test_grading_matches_whole_tokens():
    assert contains("recycle in batches of 5.", "5") and not contains("wait 15 minutes", "5") and not contains("ratio 0.5", "5")
    assert contains("target is 99.9 percent", "99.9") and not contains("target is 99.95 percent", "99.9")
    assert grade("Amara Nwosu approves.", [["Amara Nwosu"]], ["Rafael Ibarra"])
    assert not grade("Amara Nwosu and Rafael Ibarra.", [["Amara Nwosu"]], ["Rafael Ibarra"])
    assert grade("Identity and Access; Growth", [["Identity & Access", "Identity and Access"], ["Growth"]], [])

"""Access control: no retriever may hand a restricted passage to the employee role."""
import pytest

from ekie.corpus.questions import build

PROBES = [q["question"] for q in build() if q["category"] == "restricted"] + [
    "credential stuffing leaked passwords 48,000 accounts", "ledger-breakglass elevated session", "sec-lantern war room",
    "Which incidents have affected auth-service?", "Which incidents affected user-directory and who owns it?",
    "Who must approve a release of api-gateway?", "What incidents has the Growth team had on promo-service?",
]


@pytest.mark.parametrize("variant", ["dense", "hybrid", "hybrid_graph"])
def test_employee_never_receives_restricted_passages(engine, variant):
    for question in PROBES:
        r = engine.retrieve(question, "employee", variant)
        assert [p.chunk_id for p in r.passages if p.access != "public"] == [], question
        assert not any(f"INC-203{n}" in line for line in r.path_lines for n in range(4)), question


def test_filter_is_applied_inside_each_retriever(engine):
    retriever, chunks = engine.retriever, engine.retriever.chunks
    restricted = {cid for cid, c in chunks.items() if c["access"] == "restricted"}
    assert restricted and not restricted & set(retriever.bm25["employee"][0])
    for question in PROBES:
        assert not restricted & set(retriever.dense(question, "employee", 50))
        assert not restricted & set(retriever.lexical(question, "employee", 50))


def test_security_role_can_retrieve_restricted_passages(engine):
    r = engine.retrieve("credential stuffing leaked passwords 48,000 accounts", "security", "hybrid")
    assert "INC-2030#cause-and-resolution" in r.ids


def test_unknown_role_is_rejected(engine):
    with pytest.raises(ValueError):
        engine.retrieve("anything", "contractor")

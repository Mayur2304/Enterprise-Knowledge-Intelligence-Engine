import json
from collections import Counter

from ekie.corpus.generate import render
from ekie.corpus.questions import build


def test_corpus_on_disk_matches_generator(settings):
    docs = render()
    assert 120 <= len(docs) <= 200
    for rel, text in docs.items():
        assert (settings.paths.data / rel).read_text(encoding="utf-8") == text, f"{rel} is stale; run `ekie generate-data`"


def test_question_set_shape(settings):
    on_disk = [json.loads(line) for line in (settings.paths.data / "eval" / "questions.jsonl").read_text(encoding="utf-8").splitlines()]
    assert on_disk == build()
    assert len(on_disk) == 60 and len({q["id"] for q in on_disk}) == 60
    assert Counter(q["split"] for q in on_disk) == {"dev": 30, "test": 30}
    assert Counter((q["split"], q["category"]) for q in on_disk)[("test", "multi")] == 12


def test_labels_are_backed_by_the_evidence(engine):
    chunks = engine.retriever.chunks
    for q in build():
        assert all(e in chunks for e in q["evidence"]), q["id"]
        evidence_text = " ".join(chunks[e]["text"] for e in q["evidence"]).lower()
        for alternatives in q["include"]:
            assert any(a.lower() in evidence_text for a in alternatives), f"{q['id']}: {alternatives} is not stated in its evidence"
        if q["category"] == "restricted":
            assert any(chunks[e]["access"] == "restricted" for e in q["evidence"]), q["id"]
        elif q["evidence"]:
            assert all(chunks[e]["access"] == "public" for e in q["evidence"]), q["id"]

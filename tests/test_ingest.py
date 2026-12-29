from qdrant_client import QdrantClient

from conftest import HashEmbedder
from ekie.ingest import ingest


def test_counts_and_versions(ingest_report, engine):
    assert ingest_report["documents"] == 151 and ingest_report["superseded"] == 4
    assert ingest_report["vectors_stored"] == ingest_report["chunks"] == len(engine.retriever.chunks)
    # Only the newest version of a document is indexed.
    oncall = engine.retriever.chunks["POL-oncall#compensation"]
    assert oncall["version"] == 2 and "one day off" in oncall["text"] and "half a day" not in oncall["text"]
    assert not any("half a day" in c["text"] for c in engine.retriever.chunks.values())


def test_ingest_is_repeatable_and_incremental(data_copy):
    client = QdrantClient(":memory:")
    first = ingest(data_copy, HashEmbedder(), client=client)
    assert first["embedded"] == first["chunks"]
    manifest = (data_copy.paths.index / "manifest.json").read_bytes()

    again = ingest(data_copy, HashEmbedder(), client=client)
    assert again["embedded"] == 0 and again["removed"] == 0 and again["unchanged"] == first["chunks"]
    assert (data_copy.paths.index / "manifest.json").read_bytes() == manifest

    # Editing one section re-embeds exactly that chunk; deleting a document removes its chunks.
    doc = data_copy.paths.data / "docs" / "services" / "SVC-media-store.md"
    doc.write_text(doc.read_text(encoding="utf-8").replace("7 years", "8 years"), encoding="utf-8")
    (data_copy.paths.data / "docs" / "runbooks" / "RB-tax-engine-1.md").unlink()
    third = ingest(data_copy, HashEmbedder(), client=client)
    assert third["embedded"] == 1 and third["removed"] == 1 and third["vectors_stored"] == first["chunks"] - 1
    client.close()

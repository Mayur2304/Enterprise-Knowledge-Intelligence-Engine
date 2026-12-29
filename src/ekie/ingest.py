"""Repeatable ingestion: documents -> chunks with stable IDs -> vector index, lexical corpus and graph.

Running it twice changes nothing: chunk IDs are derived from the document ID and section, and a content
hash decides which chunks need to be embedded again.
"""
import hashlib
import json
import re
import uuid
from pathlib import Path

import yaml

from .config import Settings
from .graph import build_graph, save_graph

COLLECTION = "chunks"


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def point_id(chunk_id: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"ekie/{chunk_id}"))


def parse_document(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    _, front, body = raw.split("---\n", 2)
    meta = yaml.safe_load(front)
    sections = [(m.group(1).strip(), m.group(2).strip())
                for m in re.finditer(r"^## (.+?)\n(.*?)(?=^## |\Z)", body, re.S | re.M)]
    return {**meta, "sections": sections, "path": path}


def load_documents(data_dir: Path) -> tuple[list[dict], list[dict]]:
    """Return (current documents, superseded documents). Only the highest version of a doc_id is current."""
    by_id: dict[str, list[dict]] = {}
    for path in sorted((data_dir / "docs").rglob("*.md")):
        doc = parse_document(path)
        by_id.setdefault(doc["doc_id"], []).append(doc)
    current, superseded = [], []
    for versions in by_id.values():
        versions.sort(key=lambda d: d["version"])
        current.append(versions[-1])
        superseded.extend(versions[:-1])
    return current, superseded


def chunk_document(doc: dict, settings: Settings) -> list[dict]:
    base = {k: doc[k] for k in ("doc_id", "title", "access", "version") if k in doc}
    base.update(doc_type=doc["type"], date=str(doc.get("date", "")), service=doc.get("service", ""),
                source=doc["path"].relative_to(settings.paths.data).as_posix())
    if doc["type"] in settings.chunking.whole_doc_types:
        parts = [("Full", " ".join(f"{h}: {t}" for h, t in doc["sections"]))]
    else:
        parts = []
        for heading, text in doc["sections"]:
            # Long sections are split on sentence boundaries; nothing in the demo corpus is long enough to need it.
            pieces, current = [], ""
            for sentence in re.split(r"(?<=[.!?])\s+", text):
                if current and len(current) + len(sentence) > settings.chunking.max_chars:
                    pieces.append(current)
                    current = ""
                current = f"{current} {sentence}".strip()
            pieces.append(current)
            parts += [(heading if len(pieces) == 1 else f"{heading} {i}", p) for i, p in enumerate(pieces, 1)]
    chunks = []
    for section, body in parts:
        text = f"{doc['title']} | {section}\n{body}" if section != "Full" else f"{doc['title']}\n{body}"
        chunks.append({**base, "chunk_id": f"{doc['doc_id']}#{slug(section)}", "section": section, "text": text,
                       "hash": hashlib.sha256(f"{doc['access']}|{text}".encode()).hexdigest()[:16]})
    return chunks


def open_qdrant(settings: Settings):
    import os

    from qdrant_client import QdrantClient

    if os.environ.get("QDRANT_URL"):
        return QdrantClient(url=os.environ["QDRANT_URL"], api_key=os.environ.get("QDRANT_API_KEY"))
    return QdrantClient(path=str(settings.paths.index / "qdrant"))


def ingest(settings: Settings, embedder, client=None, full: bool = False) -> dict:
    from qdrant_client import models as qm

    index = settings.paths.index
    index.mkdir(parents=True, exist_ok=True)
    docs, superseded = load_documents(settings.paths.data)
    chunks = [c for d in sorted(docs, key=lambda d: d["doc_id"]) for c in chunk_document(d, settings)]
    by_id = {c["chunk_id"]: c for c in chunks}
    if len(by_id) != len(chunks):
        raise ValueError("duplicate chunk IDs")

    manifest_path = index / "manifest.json"
    old = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.exists() and not full else {}
    own_client = client is None
    client = client or open_qdrant(settings)
    try:
        dim = embedder.dimension
        fresh = (old.get("embedding_model") != embedder.name or not client.collection_exists(COLLECTION))
        if fresh:
            if client.collection_exists(COLLECTION):
                client.delete_collection(COLLECTION)
            client.create_collection(COLLECTION, vectors_config=qm.VectorParams(size=dim, distance=qm.Distance.COSINE))
            old_hashes = {}
        else:
            old_hashes = old.get("chunks", {})

        changed = [c for c in chunks if old_hashes.get(c["chunk_id"]) != c["hash"]]
        removed = [cid for cid in old_hashes if cid not in by_id]
        if changed:
            vectors = embedder.embed_documents([c["text"] for c in changed])
            client.upsert(COLLECTION, points=[
                qm.PointStruct(id=point_id(c["chunk_id"]), vector=v.tolist(),
                               payload={"chunk_id": c["chunk_id"], "access": c["access"], "doc_type": c["doc_type"]})
                for c, v in zip(changed, vectors)])
        if removed:
            client.delete(COLLECTION, points_selector=qm.PointIdsList(points=[point_id(c) for c in removed]))
        stored = client.count(COLLECTION, exact=True).count
    finally:
        if own_client:
            client.close()

    (index / "chunks.jsonl").write_text("".join(json.dumps(c, ensure_ascii=False) + "\n" for c in chunks), encoding="utf-8", newline="\n")
    graph, warnings = build_graph(settings.paths.data, by_id)
    save_graph(graph, index / "graph.json")

    kinds = {}
    for _, d in graph.nodes(data=True):
        kinds[d["kind"]] = kinds.get(d["kind"], 0) + 1
    relations = {}
    for _, _, d in graph.edges(data=True):
        relations[d["relation"]] = relations.get(d["relation"], 0) + 1
    manifest = {
        "embedding_model": embedder.name,
        "documents": len(docs), "superseded_versions": sorted(f"{d['doc_id']} v{d['version']}" for d in superseded),
        "chunks": {c["chunk_id"]: c["hash"] for c in chunks},
        "graph": {"nodes": kinds, "edges": relations, "provenance_warnings": warnings},
    }
    manifest_path.write_text(json.dumps(manifest, indent=1, sort_keys=True), encoding="utf-8", newline="\n")
    return {"documents": len(docs), "superseded": len(superseded), "chunks": len(chunks), "embedded": len(changed),
            "removed": len(removed), "unchanged": len(chunks) - len(changed), "vectors_stored": stored,
            "graph_nodes": kinds, "graph_edges": relations, "provenance_warnings": warnings}

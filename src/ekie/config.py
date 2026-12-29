"""Settings: config.yaml plus EKIE_<SECTION>_<KEY> environment overrides."""
import os
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel


class Paths(BaseModel):
    data: Path
    index: Path
    logs: Path
    results: Path


class Models(BaseModel):
    embedding: str
    query_prefix: str = ""
    reranker: str
    llm: str
    llm_effort: str = "medium"
    llm_fallbacks: bool = True
    llm_timeout_seconds: float = 60
    generator: str = "auto"


class Chunking(BaseModel):
    whole_doc_types: list[str]
    max_chars: int = 1200


class Retrieval(BaseModel):
    variant: str = "hybrid_graph"
    dense_k: int = 20
    lexical_k: int = 20
    rrf_k: int = 60
    rerank_k: int = 20
    max_passages: int = 12
    context_token_budget: int = 1000
    graph_max_passages: int = 10
    graph_max_nodes: int = 40


class Abstention(BaseModel):
    min_rerank_score: float


class Settings(BaseModel):
    root: Path
    paths: Paths
    models: Models
    chunking: Chunking
    retrieval: Retrieval
    abstention: Abstention
    roles: dict[str, list[str]]

    def allowed_access(self, role: str) -> list[str]:
        if role not in self.roles:
            raise ValueError(f"unknown role: {role}")
        return self.roles[role]


def load_settings(root: Path | None = None) -> Settings:
    root = Path(root or os.environ.get("EKIE_HOME") or Path.cwd()).resolve()
    raw = yaml.safe_load((root / "config.yaml").read_text(encoding="utf-8"))
    for section, values in raw.items():
        if section == "roles":
            continue
        for key in values:
            override = os.environ.get(f"EKIE_{section}_{key}".upper())
            if override is not None:
                values[key] = yaml.safe_load(override)
    raw["paths"] = {k: (root / v) for k, v in raw["paths"].items()}
    return Settings(root=root, **raw)


@lru_cache
def get_settings() -> Settings:
    return load_settings()

"""HTTP API and minimal search UI.

  GET  /         search page
  GET  /health   liveness plus index, graph and model versions
  POST /query    {"question": "...", "variant": "hybrid_graph"}  with  Authorization: Bearer <token>

The caller's role comes from the token, never from the request body, so a client cannot ask for more
access than it was issued.
"""
import logging
import os
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from .config import get_settings

log = logging.getLogger("ekie.api")
DEMO_TOKENS = {"demo-employee": "employee", "demo-security": "security"}


def load_tokens() -> tuple[dict[str, str], bool]:
    """EKIE_TOKENS="token=role,token=role". Without it the published demo tokens are used."""
    raw = os.environ.get("EKIE_TOKENS", "").strip()
    if not raw:
        return dict(DEMO_TOKENS), True
    return dict(pair.split("=", 1) for pair in raw.split(",") if "=" in pair), False


class QueryRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    variant: Literal["dense", "hybrid", "hybrid_graph"] | None = None
    include_passages: bool = True


def create_app(engine=None) -> FastAPI:
    state = {"engine": engine, "started": time.time()}
    tokens, demo_tokens = load_tokens()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if state["engine"] is None:
            from .pipeline import Engine

            state["engine"] = Engine(get_settings())
            state["owned"] = True
        yield
        if state.get("owned"):
            state["engine"].close()

    app = FastAPI(title="Enterprise Knowledge Intelligence Engine", version="0.1.0", lifespan=lifespan)

    def role_from_token(authorization: str | None = Header(default=None)) -> str:
        scheme, _, token = (authorization or "").partition(" ")
        role = tokens.get(token.strip()) if scheme.lower() == "bearer" else None
        if role is None or role not in state["engine"].s.roles:
            raise HTTPException(status_code=401, detail="missing or invalid bearer token", headers={"WWW-Authenticate": "Bearer"})
        return role

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception):
        log.exception("unhandled error on %s", request.url.path)
        return JSONResponse(status_code=500, content={"detail": "internal error"})

    @app.get("/", include_in_schema=False)
    def ui():
        return FileResponse(Path(__file__).parent / "static" / "index.html")

    @app.get("/health")
    def health():
        e = state["engine"]
        g = e.retriever.manifest["graph"]
        return {"status": "ok", "uptime_seconds": round(time.time() - state["started"]),
                "index": {"documents": e.retriever.manifest["documents"], "chunks": len(e.retriever.chunks), "graph_nodes": g["nodes"], "graph_edges": g["edges"]},
                "models": {"embedding": e.s.models.embedding, "reranker": e.s.models.reranker,
                           "generator": e.generator.name, "llm": e.s.models.llm if e.generator.name == "claude" else None},
                "default_variant": e.s.retrieval.variant, "demo_tokens": demo_tokens}

    @app.post("/query")
    def query(body: QueryRequest, response: Response, role: str = Depends(role_from_token)):
        result = state["engine"].answer(body.question.strip(), role, body.variant)
        response.headers["X-Trace-Id"] = result["trace_id"]
        if not body.include_passages:
            result = {k: v for k, v in result.items() if k != "passages"}
        return result

    return app


app = create_app()

# Self-contained image: dependencies, both small models and the built index are baked in, so the
# container starts without network access (apart from the optional hosted LLM).
FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy EKIE_HOME=/app HF_HOME=/app/.cache/huggingface PATH="/app/.venv/bin:$PATH"

COPY pyproject.toml uv.lock README.md ./
RUN uv sync --frozen --no-dev --no-install-project
COPY config.yaml ./
COPY src ./src
COPY data ./data
RUN uv sync --frozen --no-dev

# One reproducible ingestion command builds the vector index, lexical corpus and graph.
RUN ekie ingest \
 && python -c "from sentence_transformers import CrossEncoder; CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')"
ENV HF_HUB_OFFLINE=1

RUN useradd --create-home app && mkdir -p logs && chown -R app:app /app
USER app
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=120s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=4)"
CMD ["uvicorn", "ekie.api:app", "--host", "0.0.0.0", "--port", "8000"]

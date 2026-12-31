# Enterprise Knowledge Intelligence Engine

A question-answering service over a fictional company's runbooks, service catalog, ownership records, incident notes and policies. It answers questions that need several documents joined together, for example:

> **Who must approve a release of product-catalog right now?**
> Correct answer: Amara Nwosu (Storefront owns product-catalog) and Ingrid Solberg (product-catalog depends on media-store, which has an open severity 2 incident, and Platform Runtime owns media-store).

No single document says that. The answer needs the release policy, a dependency list, an incident note, two ownership records and two team charters. The engine finds them by combining dense retrieval, BM25 and a bounded walk over a small knowledge graph, and returns the answer with the passages it cites and the relationship path it followed.

Everything here is synthetic. The company, people and incidents are invented.

## Results

Held-out test split: 30 questions the system was never tuned on (8 single-hop, 12 multi-hop, 5 unanswerable, 5 permission-restricted). CPU only, AMD Ryzen 5 3550H.

| Retrieval strategy | Evidence in context | Multi-hop questions with all evidence retrieved | Single-hop, all evidence retrieved | MRR | Restricted passages exposed | p95 latency | Context tokens |
|---|---|---|---|---|---|---|---|
| Dense only (no rerank) | 83% | 4 of 12 | 8 of 8 | 0.72 | 0 | 135 ms | 714 |
| Dense + rerank | 84% | 3 of 12 | 8 of 8 | 0.79 | 0 | 1034 ms | 724 |
| Hybrid (dense + BM25, RRF) + rerank | 84% | 3 of 12 | 8 of 8 | 0.78 | 0 | 927 ms | 735 |
| **Hybrid + graph** + rerank | **97%** | **10 of 12** | 8 of 8 | 0.83 | 0 | 1071 ms | 794 |

What the numbers say:

- **The graph is what makes multi-hop questions answerable.** It lifts fully supported multi-hop questions from 3 to 10 of 12, for about 8% more context tokens and no meaningful latency cost (the graph walk takes about 2 ms).
- **The graph is unnecessary for single-hop questions.** All three strategies retrieve the evidence for every single-hop question.
- **Adding BM25 did not help on the test split** (it did on the development split: MRR 0.78 to 0.83). On a corpus this small and clean, dense retrieval already finds exact names. This is reported as measured, not hidden.
- **Reranking costs 0.7 to 0.9 s on this CPU**, which is roughly 85% of retrieval time, and improves ranking (MRR 0.72 to 0.79) without bringing in any new evidence.
- **No restricted passage reached the employee role** in any strategy, and the security role retrieved 100% of the same evidence.

**Not measured yet: answer quality.** Answer correctness, citation precision and LLM-level abstention need a hosted LLM, and no credentials were available when these results were produced. `ekie eval --split test` fills those columns in automatically once credentials are set. Full report, metric definitions and failure analysis: [docs/evaluation.md](docs/evaluation.md).

## Architecture

```mermaid
flowchart LR
    D[Markdown docs<br>+ CSV catalog] --> I[Ingestion<br>versions, chunks, stable IDs]
    I --> V[(Qdrant<br>vectors)]
    I --> L[(BM25<br>one index per role)]
    I --> G[(NetworkX graph<br>edges with provenance)]
    Q[Question + role] --> R{Router}
    R -->|always| H[Dense + BM25<br>RRF fusion]
    R -->|entity + relationship cue| T[Bounded graph walk<br>hydrate passages]
    V --> H
    L --> H
    G --> T
    H --> X[Cross-encoder rerank]
    X --> C[Token-budgeted context]
    T --> C
    C --> A[Confidence gate, LLM answer,<br>citation validation]
    A --> O[Answer + citations<br>+ relationship path + trace]
```

| Stage | What it does | Code |
|---|---|---|
| Ingestion | Keeps only the newest version of each document, chunks by section, gives every chunk a stable ID such as `INC-2035#summary`, and re-embeds only chunks whose content hash changed | [src/ekie/ingest.py](src/ekie/ingest.py) |
| Graph | 72 nodes (27 services, 8 teams, 37 incidents) and 111 edges (`OWNS`, `DEPENDS_ON`, `AFFECTS`). Ownership and dependencies come from the CSV catalog; incident relations are extracted from incident notes. Every edge records its source and the passage that states it | [src/ekie/graph.py](src/ekie/graph.py) |
| Retrieval | Dense (bge-small), BM25, reciprocal rank fusion, graph walk, cross-encoder rerank, context assembly under a passage and token budget | [src/ekie/retrieval.py](src/ekie/retrieval.py) |
| Generation | Claude, or a local open-source model through Ollama, with a structured output (answerable, answer, citations with verbatim quotes). Each citation is checked against the supplied passages before the answer is returned | [src/ekie/generate.py](src/ekie/generate.py) |
| Pipeline | Confidence gate, safe fallback when the LLM fails, trace log | [src/ekie/pipeline.py](src/ekie/pipeline.py) |
| API and UI | FastAPI with `/query`, `/health` and a one-page search UI | [src/ekie/api.py](src/ekie/api.py) |
| Streamlit frontend | Single-process app for hosting: ask questions, switch role and retrieval strategy, see citations, relationship path and saved evaluation results. Hosting steps: [docs/deployment.md](docs/deployment.md) | [streamlit_app.py](streamlit_app.py) |
| Evaluation | One command that produces the tables above | [src/ekie/evaluation/run.py](src/ekie/evaluation/run.py) |
| LLM-judged evaluation | DeepEval metrics in four tiers: contextual recall and precision for the retriever, faithfulness and answer relevancy for the generator, the RAG triad for the pipeline, and G-Eval correctness and completeness for the application. See [docs/evaluation.md](docs/evaluation.md) | [src/ekie/evaluation/judge.py](src/ekie/evaluation/judge.py) |

## Quick start

Requires Python 3.11 to 3.13 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                      # install dependencies (CPU-only PyTorch)
uv run ekie ingest           # build the vector index, BM25 corpus and graph (one command, repeatable)
uv run ekie serve            # API and search UI on http://127.0.0.1:8000
uv run streamlit run streamlit_app.py   # or the Streamlit frontend on http://localhost:8501
```

Answer generation uses Claude. Sign in once, or set a key:

```bash
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

Without credentials the service still runs: it returns the retrieved passages verbatim, labelled as `extractive`, instead of a written answer.

To write answers with a free local model instead, install [Ollama](https://ollama.com) and select it:

```bash
ollama pull llama3.2:3b
EKIE_MODELS_GENERATOR=ollama uv run ekie serve    # PowerShell: $env:EKIE_MODELS_GENERATOR = "ollama"; uv run ekie serve
```

The model is set by `ollama_model` in [config.yaml](config.yaml). A small local model joins facts across passages less reliably than Claude and quotes less exactly, so more answers are withheld by citation validation. If Ollama is not running, the service falls back to `extractive` with a warning.

Other commands:

```bash
uv run ekie ask "Which services depend on feature-store, and which team owns each of them?"
uv run ekie eval --split dev          # reproducible evaluation; writes results/eval_dev.md and .json
uv run --group judge ekie judge --split dev --limit 3   # LLM-judged metrics with DeepEval (faithfulness, answer relevancy, ...)
uv run ekie generate-data             # regenerate the synthetic corpus and questions (deterministic)
uv run pytest -m "not models"         # 41 unit tests, about 15 seconds, no model downloads
uv run pytest -m models               # retrieval regression check with the real models
docker compose up --build             # containerised service with a health check
```

## Example

```bash
curl -s http://127.0.0.1:8000/query \
  -H "Authorization: Bearer demo-employee" -H "Content-Type: application/json" \
  -d '{"question": "Who must approve a release of product-catalog right now?"}'
```

Abridged response (the passages and relationship path are real output; `answer` is written by the LLM when credentials are configured):

```json
{
  "trace_id": "…",
  "route": "graph+hybrid",
  "graph": {
    "entities": ["product-catalog"],
    "paths": [
      "Storefront -OWNS-> product-catalog [OWN-product-catalog#full]",
      "product-catalog -DEPENDS_ON-> media-store [SVC-product-catalog#dependencies]",
      "Platform Runtime -OWNS-> media-store [OWN-media-store#full]",
      "INC-2035 -AFFECTS-> media-store (Open, severity 2, origin) [INC-2035#summary]"
    ]
  },
  "passages": ["POL-release-approval#normal-releases", "OWN-product-catalog#full", "SVC-product-catalog#dependencies",
               "POL-release-approval#releases-with-an-affected-dependency", "TEAM-storefront#contacts", "OWN-media-store#full",
               "INC-2035#summary", "TEAM-platform-runtime#contacts"],
  "timings_ms": {"dense": 107, "lexical": 2, "rerank": 904, "graph": 1, "retrieval": 1014}
}
```

The same question about restricted material gives different results by role. Asked with the `demo-employee` token, "How many accounts were targeted in the credential stuffing campaign?" returns "I could not find this in the documents you have access to." Asked with `demo-security`, it retrieves `INC-2030` and answers.

## Design decisions

**Start with the baseline.** Dense-only retrieval was built and measured first. Every later component (BM25, reranker, graph) is compared against it on the same questions with the same context budget.

**The graph stores relationships, the documents store facts.** The graph has only three entity types and three relations. It never answers a question directly. A graph walk produces a list of passages to load ("hydrate"), and the LLM answers from those passages. This keeps every claim traceable to text and keeps the graph small enough to check by hand.

**Every edge has provenance, and it is verified.** Ingestion fails if an edge's passage does not mention both ends of the relation. Provenance is also the access-control handle: an edge whose passage is restricted cannot be walked by a role that cannot read that passage.

**The router is rules, not a model.** A question takes the graph route when it names a known service, team or incident *and* uses a relationship word (owns, depends, approve, incident, release). This costs nothing, is deterministic and is easy to explain. Its weakness is covered below.

**Graph passages are not left to the reranker.** A bridge passage such as "media-store is owned by Platform Runtime" looks irrelevant to "who approves a product-catalog release?" when scored on its own, so a cross-encoder ranks it low. Graph passages therefore get up to 10 of the 14 context slots directly, and the reranked hybrid results fill the rest.

**Access is filtered before retrieval, in every retriever.** Dense search uses a Qdrant payload filter. BM25 keeps a separate index per role, so restricted text does not even influence term statistics for an employee. The role comes from the bearer token, never from the request body.

**Three layers of abstention.** (1) If the best rerank score is below -3.0 and the graph found nothing, the LLM is not called. (2) The LLM is told to say when the passages do not contain the answer. (3) An answer whose citations all fail validation is withheld.

**Citations are validated, not trusted.** The LLM must return each citation as a passage ID plus a verbatim quote. A citation is dropped if the ID was not in the context or the quote does not occur in that passage.

**Failures degrade safely.** If the LLM call fails (timeout, rate limit, bad credentials), the service returns the retrieved passages with a warning instead of an error or an unverified answer.

## When the graph helps, when it does not, and where it fails

| Case | Example | What happened |
|---|---|---|
| Helps | "pricing-engine has a release planned for tomorrow. Whose approval does it need?" | Hybrid misses the open incident on the dependency and the second team's charter, because neither mentions pricing-engine. The graph walk reaches them in three hops |
| Unnecessary | "Which team owns search-api?" | Routed to the graph, but hybrid already ranks the ownership record first. The graph only adds tokens (695 against 672) |
| Fails: entity not named | "Which datastore backs the service where the 'Daily close out of balance' incident began?" | The incident is described by title, not by ID, so the router finds no entity and falls back to hybrid, which misses the datastore passage |
| Fails: crowding | "We want to ship template-renderer today. Who has to sign off?" (held-out) | The graph finds the whole chain, but takes 10 of 14 slots, and the release policy is not among the top 4 reranked passages because the question says "ship" and "sign off" where the policy says "release" and "approval" |

## Limitations

- **Small, clean, synthetic corpus.** 151 documents written from templates. Real documents are longer, messier and contradict each other. Results will not transfer directly.
- **Questions and system have the same author.** The test split was held out and run once, but the same person wrote the corpus, the questions and the router's cue words. Independent questions would be a stronger test.
- **Answer quality is not measured yet** (see Results).
- **The router depends on exact names.** Descriptions ("the service that issues access tokens") and misspellings are not linked.
- **Incident extraction is a regular expression** tied to the incident note template. Free-form notes would need an LLM extractor with human review.
- **Aggregate questions are out of scope.** "Which team owns the most tier 1 services?" needs a query over the whole graph, not a bounded walk.
- **Latency is dominated by a cross-encoder on CPU.** A quantised or ONNX reranker, or reranking fewer candidates, is the obvious next step.
- **Demo-grade security.** Two static bearer tokens, no rate limiting, no TLS. Replace `EKIE_TOKENS` and put a gateway in front before exposing it.
- **The Docker image has not been built on the development machine** (no Docker there). The Dockerfile follows the same commands as the quick start.
- **Vector store runs embedded.** Local Qdrant allows one process at a time; stop the server before re-running `ekie ingest`, or set `QDRANT_URL` to use a Qdrant server.

## Repository layout

```
config.yaml              versioned configuration (models, budgets, thresholds, roles)
data/catalog/*.csv       fictional service catalog: teams, services, dependencies
data/docs/**/*.md        151 documents plus 4 superseded versions
data/eval/questions.jsonl  60 labelled questions, 30 development and 30 held-out
src/ekie/                application code
tests/                   unit tests and the retrieval regression check
results/                 saved evaluation output for both splits
streamlit_app.py         Streamlit frontend
docs/evaluation.md       evaluation report
docs/deployment.md       how to host the app
```

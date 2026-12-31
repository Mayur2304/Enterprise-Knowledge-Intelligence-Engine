"""Streamlit frontend. Runs the whole engine in one process, so it can be hosted as a single app.

Local:   uv run streamlit run streamlit_app.py
Hosted:  see docs/deployment.md
"""
import json
import os
import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
os.environ.setdefault("EKIE_HOME", str(ROOT))

st.set_page_config(page_title="Halden Commerce knowledge search", page_icon="🔎", layout="wide")

ROLES = {"Employee": "employee", "Security officer": "security"}
VARIANTS = {"Hybrid + graph": "hybrid_graph", "Hybrid (dense + BM25)": "hybrid", "Dense only": "dense"}
EXAMPLES = [
    "Who must approve a release of product-catalog right now?",
    "Which services depend on feature-store, and which team owns each of them?",
    "What should I do when config-store loses quorum?",
    "How many accounts were targeted in the credential stuffing campaign?",
    "Who is the CEO of Halden Commerce?",
]
# A public demo with an LLM key spends the owner's money, so each browser session gets a small allowance.
MAX_LLM_QUESTIONS = int(os.environ.get("EKIE_DEMO_MAX_QUESTIONS", "15"))


def secrets_to_env() -> None:
    """Hosting platforms store secrets outside the environment; the engine reads environment variables."""
    try:
        for key in ("ANTHROPIC_API_KEY", "EKIE_MODELS_LLM", "EKIE_MODELS_LLM_EFFORT", "EKIE_DEMO_MAX_QUESTIONS"):
            if key in st.secrets and not os.environ.get(key):
                os.environ[key] = str(st.secrets[key])
    except Exception:   # no secrets file configured
        pass


@st.cache_resource(show_spinner="Loading models and building the index. The first start takes a minute or two…")
def get_engine():
    from ekie.config import load_settings
    from ekie.ingest import ingest
    from ekie.models import Embedder, Reranker
    from ekie.pipeline import Engine

    settings = load_settings(ROOT)
    embedder = Embedder(settings.models.embedding, settings.models.query_prefix)
    ingest(settings, embedder)   # incremental: only embeds what changed, so this is cheap after the first start
    return Engine(settings, embedder=embedder, reranker=Reranker(settings.models.reranker))


def md_safe(text: str) -> str:
    """Show model and document text literally: no headings from '#channel', no LaTeX from '$'."""
    return text.replace("\\", "\\\\").replace("#", "\\#").replace("$", "\\$").replace("<", "&lt;")


def show_result(result: dict) -> None:
    if result["answerable"]:
        st.success(md_safe(result["answer"]))
    else:
        st.warning(md_safe(result["answer"]))
    for warning in result["warnings"]:
        st.caption("Note: " + md_safe(warning))

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Route", "Graph + hybrid" if result["graph"]["used"] else result["route"].capitalize())
    c2.metric("Passages used", len(result["passages"]))
    c3.metric("Retrieval time", f"{result['timings_ms']['retrieval'] / 1000:.2f} s")
    c4.metric("Answer written by", result["model"] or ("passages only" if result["generator"] == "extractive" else "not called"))

    left, right = st.columns(2)
    with left:
        st.subheader("Cited passages")
        if not result["citations"]:
            st.caption("No citations, because no answer was given.")
        for c in result["citations"]:
            st.markdown(f"**`{c['source_id']}`** {md_safe(c['title'])}")
            st.caption("“" + md_safe(c["quote"]) + "”")
    with right:
        st.subheader("Relationship path")
        if result["graph"]["used"]:
            st.code("\n".join(result["graph"]["paths"]), language=None, wrap_lines=True)
        else:
            st.caption("Graph not used: " + md_safe(result["graph"]["reason"]) + ".")

    with st.expander(f"All {len(result['passages'])} retrieved passages"):
        for p in result["passages"]:
            score = "" if p["rerank_score"] is None else f" · rerank score {p['rerank_score']}"
            st.markdown(f"**`{p['chunk_id']}`** · found by {', '.join(p['sources'])}{score}")
            st.caption(md_safe(p["text"].split("\n", 1)[-1]))
    st.caption(f"Trace {result['trace_id']} · about {result['context_tokens_estimate']} context tokens · timings (ms): "
               + ", ".join(f"{k} {v:.0f}" for k, v in result["timings_ms"].items()))


def pct(value) -> str:
    """Reports saved before a metric was added do not have it."""
    return "n/a" if value is None else f"{value:.0%}"


def show_evaluation() -> None:
    path = ROOT / "results" / "eval_test.json"
    if not path.exists():
        st.info("No saved evaluation found. Run `ekie eval --split test` to create it.")
        return
    report = json.loads(path.read_text(encoding="utf-8"))
    st.markdown(f"**Held-out test split: {report['n_questions']} questions the system was never tuned on.** Measured on a laptop CPU.")
    rows = []
    for label, m in report["retrieval"].items():
        rows.append({"Retrieval strategy": label.capitalize(),
                     "Evidence in context": f"{m['all']['context_recall']:.0%}",
                     "Context precision": pct(m["all"].get("context_precision")),
                     "Multi-hop, all evidence found": f"{round(m['multi']['fully_supported'] * m['multi']['n'])} of {m['multi']['n']}",
                     "Single-hop, all evidence found": f"{round(m['single']['fully_supported'] * m['single']['n'])} of {m['single']['n']}",
                     "MRR": f"{m['all']['mrr']:.2f}",
                     "Restricted passages exposed": m["restricted_passages_exposed"],
                     "p95 latency (ms)": round(m["latency_ms"]["p95"])})
    st.dataframe(rows, hide_index=True, width="stretch")
    if report["answers"]:
        st.markdown("**Answer quality**")
        st.dataframe([{"Retrieval strategy": k.capitalize(), "Single-hop correct": f"{m['single_hop_correct']:.0%}", "Multi-hop correct": f"{m['multi_hop_correct']:.0%}",
                       "Fact coverage": pct(m.get("fact_coverage")), "Citation precision": pct(m["citation_precision"]),
                       "Unanswerable refused": f"{m['unanswerable_abstained']:.0%}", "Restricted refused": f"{m['restricted_abstained']:.0%}"}
                      for k, m in report["answers"].items()], hide_index=True, width="stretch")
    else:
        st.caption("Answer correctness and citation precision have not been measured yet; they need a run with an LLM.")
    st.markdown("The graph route is what makes multi-hop questions answerable. It is unnecessary for single-hop questions, "
                "and it fails when a question does not name a service, team or incident. Details are in `docs/evaluation.md`.")


secrets_to_env()
engine = get_engine()
llm_on = engine.generator.name != "extractive"
metered = engine.generator.name == "claude"   # only the hosted LLM costs money, so only it gets a session allowance

with st.sidebar:
    st.header("Settings")
    role_label = st.radio("Signed in as", list(ROLES), help="Demo switch. The security officer can also read the 7 restricted documents.")
    variant_label = st.selectbox("Retrieval strategy", list(VARIANTS))
    st.divider()
    manifest = engine.retriever.manifest
    st.caption(f"{manifest['documents']} documents · {len(engine.retriever.chunks)} passages · "
               f"{sum(manifest['graph']['nodes'].values())} graph entities · {sum(manifest['graph']['edges'].values())} relationships")
    if llm_on:
        st.caption(f"Answers are written by {engine.generator.model}"
                   + (f". This demo allows {MAX_LLM_QUESTIONS} questions per session." if metered else ", running locally with Ollama."))
    else:
        st.caption("No LLM key is configured, so answers show the best-matching passages word for word.")
    st.caption("All company data is fictional.")

st.title("Halden Commerce knowledge search")
st.write("Ask about a fictional company's services, owners, runbooks and incidents. Answers come only from its documents, "
         "with the passages cited and the relationship path that connects them.")
ask_tab, eval_tab = st.tabs(["Ask", "Evaluation"])

with ask_tab:
    st.caption("Try one:")
    for column, example in zip(st.columns(len(EXAMPLES)), EXAMPLES):
        if column.button(example, width="stretch"):
            st.session_state["question"] = example
            st.session_state["run"] = True
    with st.form("ask"):
        question = st.text_input("Question", key="question", max_chars=500, placeholder=EXAMPLES[0])
        submitted = st.form_submit_button("Ask", type="primary")

    if (submitted or st.session_state.pop("run", False)) and len(question.strip()) >= 3:
        used = st.session_state.get("llm_questions", 0)
        if metered and used >= MAX_LLM_QUESTIONS:
            st.error(f"This demo session has used its {MAX_LLM_QUESTIONS} questions. Reload the page to start a new session.")
        else:
            with st.spinner("Searching…"):
                st.session_state["result"] = engine.answer(question.strip(), ROLES[role_label], VARIANTS[variant_label])
            st.session_state["llm_questions"] = used + (1 if st.session_state["result"]["usage"]["input_tokens"] else 0)
    elif submitted:
        st.error("Type a question of at least 3 characters.")

    if "result" in st.session_state:
        st.caption(f"Question: {md_safe(st.session_state['result']['question'])} · asked as {st.session_state['result']['role']}")
        show_result(st.session_state["result"])

with eval_tab:
    show_evaluation()

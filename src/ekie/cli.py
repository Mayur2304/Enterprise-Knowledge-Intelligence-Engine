"""Command line: ekie generate-data | ingest | ask | eval | judge | serve"""
import argparse
import json
import sys


def main(argv=None):
    parser = argparse.ArgumentParser(prog="ekie", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("generate-data", help="write the synthetic corpus, catalog and evaluation questions")
    p = sub.add_parser("ingest", help="chunk, embed and index the corpus and build the graph")
    p.add_argument("--full", action="store_true", help="re-embed everything instead of only changed chunks")
    p = sub.add_parser("ask", help="answer one question")
    p.add_argument("question")
    p.add_argument("--role", default="employee")
    p.add_argument("--variant", default=None)
    p.add_argument("--json", action="store_true")
    p = sub.add_parser("eval", help="run the evaluation and write results/")
    p.add_argument("--split", choices=["dev", "test"], default="dev")
    p.add_argument("--generate", choices=["auto", "on", "off"], default="auto",
                   help="also generate and grade answers (needs Claude credentials); auto = on when credentials exist")
    p = sub.add_parser("judge", help="score retrieval and answers with an LLM judge (DeepEval) and write results/")
    p.add_argument("--split", choices=["dev", "test"], default="dev")
    p.add_argument("--tier", nargs="+", choices=["retriever", "generator", "pipeline", "application"], default=None,
                   help="which tiers to run; default is all four")
    p.add_argument("--limit", type=int, default=None, help="judge only the first N questions (a local judge is slow)")
    p.add_argument("--variant", choices=["dense", "hybrid", "hybrid_graph"], default=None)
    p = sub.add_parser("serve", help="run the API and search UI")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    from .config import get_settings

    settings = get_settings()
    if args.command == "generate-data":
        from .corpus.generate import write_corpus
        from .corpus.questions import write_questions

        print(f"wrote {write_corpus(settings.paths.data)} documents and {write_questions(settings.paths.data)} questions to {settings.paths.data}")
    elif args.command == "ingest":
        from .ingest import ingest
        from .models import Embedder

        report = ingest(settings, Embedder(settings.models.embedding, settings.models.query_prefix), full=args.full)
        print(json.dumps(report, indent=1))
        if report["provenance_warnings"]:
            sys.exit("graph edges without verifiable provenance; see warnings above")
    elif args.command == "ask":
        from .pipeline import Engine

        engine = Engine(settings)
        result = engine.answer(args.question, args.role, args.variant)
        engine.close()
        if args.json:
            print(json.dumps(result, indent=1, ensure_ascii=False))
        else:
            print(("" if result["answerable"] else "[no answer] ") + result["answer"])
            for c in result["citations"]:
                print(f"  [{c['source_id']}] \"{c['quote']}\"")
            if result["graph"]["used"]:
                print("relationship path:")
                for line in result["graph"]["paths"]:
                    print("  " + line)
            print(f"route={result['route']} generator={result['generator']} trace={result['trace_id']} "
                  f"retrieval={result['timings_ms']['retrieval']}ms total={result['timings_ms']['total']}ms")
    elif args.command == "eval":
        from .evaluation.run import run

        run(settings, args.split, args.generate)
    elif args.command == "judge":
        from .evaluation.judge import TIERS, run_judge

        run_judge(settings, args.split, tuple(args.tier or TIERS), args.limit, args.variant)
    elif args.command == "serve":
        import uvicorn

        uvicorn.run("ekie.api:app", host=args.host, port=args.port)


if __name__ == "__main__":
    main()

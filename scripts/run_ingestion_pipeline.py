import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from memorypatch_lm.ingestion import IngestionPipeline, build_pipeline_from_args
from memorypatch_lm.sources import LocalFolderSource, WebSearchSource


def main() -> None:
    parser = argparse.ArgumentParser(description="Free offline memory ingestion pipeline.")
    parser.add_argument("--source-type", choices=["local-folder", "web"], default="local-folder",
                        help="local-folder = free/offline documents. web = free keyless search "
                             "(DuckDuckGo + GitHub public API); needs network but NO API key/paid plan.")
    parser.add_argument("--path", type=str, default=str(ROOT / "data" / "sample_corpus"),
                        help="Folder of .txt/.md documents (for local-folder).")
    parser.add_argument("--query", type=str, default="",
                        help="Search query (required for --source-type web).")
    parser.add_argument("--engines", type=str, default="web,github",
                        help="Comma list of free keyless search engines: "
                             "web, blog, github, arxiv, wikipedia, wiki, "
                             "stackoverflow, reddit, onion.")
    parser.add_argument("--max-results", type=int, default=4,
                        help="Max search results per engine.")
    parser.add_argument("--model-name", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--local-files-only", action="store_true",
                        help="Load the model only from the local Hugging Face cache.")
    parser.add_argument("--force-cpu", action="store_true")
    parser.add_argument("--max-claims", type=int, default=6)
    parser.add_argument("--memory-store", type=str, default="",
                        help="Path to a JSONL memory store. Loaded at start (if it "
                             "exists) and saved at end, so memory persists across runs.")
    parser.add_argument("--output", type=str, default=str(ROOT / "outputs" / "ingestion_audit.json"))
    args = parser.parse_args()

    if args.source_type == "web":
        if not args.query:
            print("ERROR: --query is required for --source-type web.")
            sys.exit(2)
        engines = tuple(e.strip() for e in args.engines.split(",") if e.strip())
        source: object = WebSearchSource(
            query=args.query,
            engines=engines,
            max_results=args.max_results,
        )
    else:
        source = LocalFolderSource(args.path)

    store = None
    if args.memory_store:
        from memorypatch_lm.memory import MemoryStore
        store = MemoryStore.from_jsonl(Path(args.memory_store))

    pipeline = build_pipeline_from_args(args, store=store)
    audit = pipeline.run([source], max_claims=args.max_claims)

    if args.memory_store:
        pipeline.store.save_jsonl(Path(args.memory_store))
        print(f"Persisted memory store: {args.memory_store} "
              f"({len(pipeline.store.memories)} memories)")

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(audit.to_dict(), indent=2), encoding="utf-8")

    r = audit.report
    print(json.dumps({
        "documents_processed": audit.documents_processed,
        "claims_extracted": audit.claims_extracted,
        "added": r["added"],
        "updated": r["updated"],
        "duplicated": r["duplicated"],
        "archived": r["archived"],
        "rejected": r["rejected"],
        "pending": r["pending"],
        "active_count": len(audit.active_memory),
        "pending_count": len(audit.pending_memory),
        "rejected_count": len(audit.rejected_memory),
    }, indent=2))
    print(f"Wrote audit: {out_path}")


if __name__ == "__main__":
    main()

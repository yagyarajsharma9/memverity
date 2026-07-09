import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from memorypatch_lm.knowledge import KnowledgeClaim, KnowledgeMemoryManager
from memorypatch_lm.llm_backend import LLMAnalyzer, LLMConfig, TransformersBackend
from memorypatch_lm.memory import MemoryStore


def bootstrap_old_memory() -> list[KnowledgeClaim]:
    return [
        KnowledgeClaim(
            key="ai.memorypatch.goal",
            value="fixed-key memory patch benchmark",
            content="Earlier working note said the goal was a fixed-key memory patch benchmark.",
            source_name="bootstrap_old_note",
            source_type="project_note",
            confidence=0.55,
        )
    ]


def source_texts() -> list[tuple[str, str]]:
    return [
        (
            "updated_goal_note",
            "The updated goal is an open-world verified permanent memory controller for small LLM agents. "
            "The system should keep old memories archived, promote verified newer knowledge, and reject weak conflicting claims.",
        ),
        (
            "weak_conflict_note",
            "A weak note says the project goal is only a fixed prompt city/job memory demo.",
        ),
    ]


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract knowledge claims from local text and consolidate memory.")
    parser.add_argument("--model-name", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--local-files-only", action="store_true")
    parser.add_argument("--force-cpu", action="store_true")
    args = parser.parse_args()

    analyzer = LLMAnalyzer(TransformersBackend(LLMConfig(
        model_name=args.model_name,
        max_new_tokens=args.max_new_tokens,
        local_files_only=args.local_files_only,
        force_cpu=args.force_cpu,
    )))

    store = MemoryStore()
    manager = KnowledgeMemoryManager(store)
    first_report = manager.ingest_claims(bootstrap_old_memory())

    extracted_claims = []
    for source_name, text in source_texts():
        claims = analyzer.extract_knowledge_claims(
            text=text,
            source_name=source_name,
            source_type="local_text",
            max_claims=4,
        )
        extracted_claims.extend(claims)

    second_report = manager.ingest_claims(extracted_claims)
    output = {
        "bootstrap_report": first_report.to_dict(),
        "ingestion_report": second_report.to_dict(),
        "extracted_claims": [
            {
                "key": claim.key,
                "value": claim.value,
                "content": claim.content,
                "source_name": claim.source_name,
                "confidence": claim.confidence,
            }
            for claim in extracted_claims
        ],
        "active_memory": [
            memory for memory in store.to_dicts()
            if memory["status"] == "active"
        ],
        "archived_memory": [
            memory for memory in store.to_dicts()
            if memory["status"] == "archived"
        ],
        "rejected_memory": [
            memory for memory in store.to_dicts()
            if memory["status"] == "rejected"
        ],
    }

    output_path = ROOT / "outputs" / "text_ingestion_demo.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2), encoding="utf-8")

    print(json.dumps({
        "extracted_claim_count": len(extracted_claims),
        "bootstrap_report": first_report.to_dict(),
        "ingestion_report": second_report.to_dict(),
        "active_memory": output["active_memory"],
    }, indent=2))
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()

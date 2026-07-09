import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from memorypatch_lm.knowledge import KnowledgeClaim, KnowledgeMemoryManager
from memorypatch_lm.memory import MemoryStore


def main() -> None:
    store = MemoryStore()
    manager = KnowledgeMemoryManager(store)

    claims = [
        KnowledgeClaim(
            key="ai.memorypatch.goal",
            value="fixed-key memory patch benchmark",
            content="Earlier project goal was a fixed-key memory patch benchmark.",
            source_name="old_project_note",
            source_type="project_note",
            confidence=0.55,
        ),
        KnowledgeClaim(
            key="ai.memorypatch.goal",
            value="open-world verified permanent memory controller",
            content="Updated goal is an open-world verified permanent memory controller for small LLM agents.",
            source_name="updated_goal",
            source_type="project_note",
            confidence=0.9,
        ),
        KnowledgeClaim(
            key="ai.memorypatch.goal",
            value="open-world verified permanent memory controller",
            content="Second source confirms the updated goal.",
            source_name="project_spec_corrected",
            source_type="project_spec",
            confidence=0.85,
        ),
        KnowledgeClaim(
            key="ai.memorypatch.goal",
            value="delete all old memory and only trust newest text",
            content="Weak conflicting claim.",
            source_name="untrusted_note",
            source_type="note",
            confidence=0.3,
        ),
    ]

    report = manager.ingest_claims(claims)
    output = {
        "report": report.to_dict(),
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

    output_path = ROOT / "outputs" / "consolidation_demo.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2), encoding="utf-8")

    print(json.dumps(report.to_dict(), indent=2))
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()

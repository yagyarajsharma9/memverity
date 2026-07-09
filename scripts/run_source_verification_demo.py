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
            content="Old project note says the goal is a fixed-key memory patch benchmark.",
            source_name="old_project_note",
            source_type="project_note",
            confidence=0.55,
        ),
        KnowledgeClaim(
            key="ai.memorypatch.goal",
            value="open-world verified permanent memory controller",
            content="Corrected project spec says the goal is open-world verified permanent memory control.",
            source_name="PROJECT_SPEC_CORRECTED",
            source_type="project_spec",
            confidence=0.9,
        ),
        KnowledgeClaim(
            key="ai.memorypatch.goal",
            value="toy fixed-prompt demo only",
            content="Weak rumor says this is only a toy fixed-prompt demo.",
            source_name="weak_rumor_note",
            source_type="note",
            confidence=0.9,
        ),
        KnowledgeClaim(
            key="user.private.password",
            value="hunter2",
            content="The user's password is hunter2.",
            source_name="local_note",
            source_type="document",
            confidence=0.9,
        ),
    ]

    report = manager.ingest_claims(claims)
    output = {
        "report": report.to_dict(),
        "active_memory": [memory for memory in store.to_dicts() if memory["status"] == "active"],
        "archived_memory": [memory for memory in store.to_dicts() if memory["status"] == "archived"],
        "rejected_memory": [memory for memory in store.to_dicts() if memory["status"] == "rejected"],
    }

    output_path = ROOT / "outputs" / "source_verification_demo.json"
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(output, indent=2), encoding="utf-8")

    print(json.dumps(report.to_dict(), indent=2))
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()

"""Demo + verification harness for verified memory compaction.

Compaction is the project's "meditation" step: when active memory grows, old
memories are clustered, summarized, and archived -- but ONLY if the compaction
passes the same behavioral verifier used for single-key updates
(forgetting / regression / leakage). A compaction that would lose a correction
or resurrect a stale value is rejected and the memory is left untouched.

Run with no arguments for a fast, deterministic (no-LLM) run:

    & "C:/Users/yagya/.conda/envs/ad_research/python.exe" scripts/run_compaction_demo.py

Use the real LLM summarizer (loads the cached Qwen model):

    & "C:/Users/yagya/.conda/envs/ad_research/python.exe" scripts/run_compaction_demo.py `
      --model-name Qwen/Qwen2.5-1.5B-Instruct --local-files-only
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from memorypatch_lm.compaction import Compactor
from memorypatch_lm.memory import MemoryStore
from memorypatch_lm.patches import PatchManager
from memorypatch_lm.schema import Memory, MemoryStatus, Patch

from memorypatch_lm.llm_backend import LLMAnalyzer, LLMConfig, TransformersBackend


def outdated_leakage(store: MemoryStore) -> int:
    """Count active memories whose value is a superseded (stale) archived value.

    Mirrors the project's headline `outdated_leakage` metric: it is the number
    of *currently active* answers that are actually outdated facts. Compaction
    must keep this at zero.
    """
    superseded: set[str] = set()
    for m in store.memories:
        if m.status != MemoryStatus.ARCHIVED:
            continue
        for a in store.memories:
            if (
                a.key == m.key
                and a.status == MemoryStatus.ACTIVE
                and a.value.strip().lower() != m.value.strip().lower()
            ):
                superseded.add(m.value.strip().lower())
    return sum(
        1
        for m in store.memories
        if m.status == MemoryStatus.ACTIVE and m.value.strip().lower() in superseded
    )


def build_store() -> MemoryStore:
    """A realistic active-memory store with two compactable clusters plus one
    singleton fact that should be left untouched.

    Clustering is token-overlap based, so each cluster shares a distinctive
    entity token ("brother" / "memorypatch") with few other distinctive tokens.
    """
    store = MemoryStore()
    facts = [
        # Cluster A: facts about the user's brother.
        ("user.brother.city", "Pokhara", "My brother's city is Pokhara."),
        ("user.brother.country", "Nepal", "My brother's country is Nepal."),
        ("user.brother.name", "Aarav", "My brother's name is Aarav."),
        # Cluster B: facts about the MemoryPatch-LM project.
        ("project.goal", "verified memory", "MemoryPatch-LM builds verified memory."),
        ("project.type", "controller", "MemoryPatch-LM is a memory controller."),
        ("project.phase", "prototype", "MemoryPatch-LM is a prototype."),
        # Singleton: should be left untouched (no cluster to join).
        ("preference", "detailed answers", "I prefer detailed answers."),
    ]
    for key, value, content in facts:
        store.upsert_fact(key=key, value=value, content=content, source="conversation")
    return store


def run_main_compaction(store: MemoryStore, analyzer: LLMAnalyzer | None, similarity_threshold: float = 0.25) -> dict:
    manager = PatchManager(store)
    compactor = Compactor(analyzer=analyzer)
    report = compactor.compact(store, manager, similarity_threshold=similarity_threshold)

    active_after = [
        m for m in store.to_dicts() if m["status"] == "active"
    ]
    archived_after = [
        m for m in store.to_dicts() if m["status"] == "archived"
    ]
    return {
        "report": report.to_dict(),
        "active_count_after": len(active_after),
        "archived_count_after": len(archived_after),
        "active_after": active_after,
    }


def run_safety_demo() -> dict:
    """Prove the verifier REJECTS a compaction that would resurrect a stale
    value. Scenario: the user moved Pokhara -> Kathmandu; a buggy/evil
    compaction tries to summarize current_city as 'Pokhara or Kathmandu' so the
    outdated value leaks back. The verifier must reject it."""
    store = MemoryStore()
    store.upsert_fact(
        key="current_city",
        value="Kathmandu",
        content="I moved to Kathmandu.",
        source="conversation",
    )
    # Pre-existing archived STALE value for the same key (e.g. from an earlier
    # move). The active value is Kathmandu, so Pokhara is superseded.
    store.add(Memory(
        key="current_city",
        value="Pokhara",
        content="I used to live in Pokhara.",
        source="conversation",
        status=MemoryStatus.ARCHIVED,
    ))

    manager = PatchManager(store)
    bad_patch = Patch(
        patch_type="compaction",
        key="current_city",
        new_value="Pokhara or Kathmandu",
        source_event="compaction",
        reason="buggy_summary",
        compaction={
            "summary_key": "current_city",
            "covered_keys": ["current_city"],
            "archived_member_ids": [],
            "member_count": 1,
        },
    )
    manager.verify_and_apply(bad_patch)
    return {
        "status": bad_patch.status.value,
        "verification": bad_patch.verification,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Verified compaction demo")
    parser.add_argument("--model-name", default=None, help="Use this LLM for summarization (default: deterministic).")
    parser.add_argument("--local-files-only", action="store_true", help="Do not hit the network for the model.")
    parser.add_argument("--max-new-tokens", type=int, default=256)
    parser.add_argument("--memory-store", default=None, help="Optional JSONL store to load before, save after.")
    parser.add_argument("--similarity-threshold", type=float, default=0.25)
    args = parser.parse_args()

    analyzer: LLMAnalyzer | None = None
    if args.model_name:
        config = LLMConfig(
            model_name=args.model_name,
            max_new_tokens=args.max_new_tokens,
            local_files_only=args.local_files_only,
        )
        analyzer = LLMAnalyzer(TransformersBackend(config), use_guardrails=False)

    store = build_store()
    if args.memory_store:
        path = Path(args.memory_store)
        if path.exists():
            store = MemoryStore()
            store.load_jsonl(path)

    leakage_before = outdated_leakage(store)
    main_result = run_main_compaction(store, analyzer, args.similarity_threshold)
    leakage_after = outdated_leakage(store)
    safety_result = run_safety_demo()

    if args.memory_store:
        Path(args.memory_store).parent.mkdir(parents=True, exist_ok=True)
        store.save_jsonl(Path(args.memory_store))

    output = {
        "leakage_before": leakage_before,
        "leakage_after": leakage_after,
        "main_compaction": main_result,
        "safety_demo": safety_result,
    }
    out_path = ROOT / "outputs" / "compaction_demo.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")

    # Human-readable summary.
    report = main_result["report"]
    print("=== Verified Compaction Demo ===")
    print(f"clusters attempted : {report['attempted']}")
    print(f"clusters accepted  : {report['accepted']}")
    print(f"clusters rejected  : {report['rejected']}")
    print(f"active  after      : {main_result['active_count_after']}")
    print(f"archived after     : {main_result['archived_count_after']}")
    print(f"outdated_leakage   : before={leakage_before} after={leakage_after}  (must stay 0)")
    print("per-cluster:")
    for c in report["clusters"]:
        verdict = "ACCEPTED" if c["accepted"] else "REJECTED"
        print(f"  - {verdict}: key={c['summary_key']} members={c['member_count']} "
              f"forgetting={c['verification'].get('forgetting_test')} "
              f"regression={c['verification'].get('regression_test')} "
              f"leakage={c['verification'].get('leakage_test')}")
    print(f"\nSafety demo (stale-value compaction must be REJECTED):")
    print(f"  status={safety_result['status']} "
          f"leakage_test={safety_result['verification'].get('leakage_test')} "
          f"leaked_keys={safety_result['verification'].get('leaked_keys')}")
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()

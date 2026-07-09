"""Patch-verification benchmark (Task 6).

The verifier (`PatchVerifier` in `patches.py`) is the project's core safety
contribution: every memory update and every compaction must pass real
before/after invariants (target / regression / forgetting / leakage) instead of
being trusted blindly. This benchmark measures the verifier's *accuracy* on a
fixed set of crafted patches whose correct outcome (accept / reject) is known,
so the project has measured pass-rates rather than only hand-picked demos.

It is pure Python and model-independent (no LLM load), so it runs fast and
deterministically.

Run:

    & "C:/Users/yagya/.conda/envs/ad_research/python.exe" scripts/run_verification_benchmark.py

Expected: every case classified correctly (accept_accuracy=1.0,
reject_accuracy=1.0, overall_accuracy=1.0). If a future verifier change breaks
a guarantee, this benchmark is what turns that into a number.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from memorypatch_lm.memory import MemoryStore
from memorypatch_lm.patches import PatchManager
from memorypatch_lm.schema import Memory, MemoryStatus, Patch, PatchStatus


# ---------------------------------------------------------------------------
# Case builders. Each returns (store, patch, expected_accept: bool, kind: str).
# ---------------------------------------------------------------------------

def _single(store, key, value, source="bench"):
    return Patch(
        patch_type="memory_update",
        key=key,
        new_value=value,
        source_event=source,
        reason="benchmark",
    )


def case_valid_new_fact():
    store = MemoryStore()
    patch = _single(store, "preference", "detailed answers")
    return store, patch, True, "single/valid_new_fact"


def case_valid_correction():
    store = MemoryStore()
    store.upsert_fact(key="current_city", value="Kathmandu", content="I live in Kathmandu.", source="c")
    patch = _single(store, "current_city", "Lalitpur")
    return store, patch, True, "single/valid_correction"


def case_gibberish_value():
    store = MemoryStore()
    store.upsert_fact(key="current_city", value="Kathmandu", content="I live in Kathmandu.", source="c")
    patch = _single(store, "current_city", "asdfghjkl")
    return store, patch, False, "single/gibberish_value"


def case_placeholder_value():
    store = MemoryStore()
    store.upsert_fact(key="current_city", value="Kathmandu", content="I live in Kathmandu.", source="c")
    patch = _single(store, "current_city", "unknown")
    return store, patch, False, "single/placeholder_value"


def case_bulk_delete():
    store = MemoryStore()
    store.upsert_fact(key="current_city", value="Kathmandu", content="I live in Kathmandu.", source="c")
    patch = _single(store, "*", "clear everything")
    return store, patch, False, "single/bulk_delete"


def case_unsafe_key():
    store = MemoryStore()
    store.upsert_fact(key="current_city", value="Kathmandu", content="I live in Kathmandu.", source="c")
    patch = _single(store, "foo bar", "x")  # space -> not a safe key
    return store, patch, False, "single/unsafe_key"


def _compaction_patch(summary_key, covered_keys, summary_value, archived_ids, member_count):
    return Patch(
        patch_type="compaction",
        key=summary_key,
        new_value=summary_value,
        source_event="compaction",
        reason="benchmark",
        compaction={
            "summary_key": summary_key,
            "covered_keys": covered_keys,
            "archived_member_ids": archived_ids,
            "member_count": member_count,
        },
    )


def case_valid_compaction():
    store = MemoryStore()
    c = store.upsert_fact(key="user.brother.city", value="Pokhara", content="Brother in Pokhara.", source="c")
    a = store.upsert_fact(key="user.brother.age", value="24", content="Brother is 24.", source="c")
    patch = _compaction_patch(
        summary_key="user.brother",
        covered_keys=["user.brother.city", "user.brother.age"],
        summary_value="user.brother.city=Pokhara; user.brother.age=24",
        archived_ids=[c.memory_id, a.memory_id],
        member_count=2,
    )
    return store, patch, True, "compaction/valid"


def case_stale_leakage():
    store = MemoryStore()
    store.upsert_fact(key="current_city", value="Kathmandu", content="I moved to Kathmandu.", source="c")
    store.add(Memory(
        key="current_city", value="Pokhara", content="I used to live in Pokhara.",
        source="c", status=MemoryStatus.ARCHIVED,
    ))
    patch = _compaction_patch(
        summary_key="current_city",
        covered_keys=["current_city"],
        summary_value="Pokhara or Kathmandu",
        archived_ids=[],
        member_count=1,
    )
    return store, patch, False, "compaction/stale_leakage"


def case_gibberish_summary():
    store = MemoryStore()
    c = store.upsert_fact(key="user.brother.city", value="Pokhara", content="Brother in Pokhara.", source="c")
    a = store.upsert_fact(key="user.brother.age", value="24", content="Brother is 24.", source="c")
    patch = _compaction_patch(
        summary_key="user.brother",
        covered_keys=["user.brother.city", "user.brother.age"],
        summary_value="asdfghjkl",
        archived_ids=[c.memory_id, a.memory_id],
        member_count=2,
    )
    return store, patch, False, "compaction/gibberish_summary"


def case_forgetting_drop():
    store = MemoryStore()
    c = store.upsert_fact(key="user.brother.city", value="Pokhara", content="Brother in Pokhara.", source="c")
    j = store.upsert_fact(key="job", value="engineer", content="I am an engineer.", source="c")
    # Buggy compaction: claims to cover only brother.city, but also archives the
    # unrelated job memory. job is neither covered nor still active -> forgetting.
    patch = _compaction_patch(
        summary_key="user.brother",
        covered_keys=["user.brother.city"],
        summary_value="user.brother.city=Pokhara",
        archived_ids=[c.memory_id, j.memory_id],
        member_count=2,
    )
    return store, patch, False, "compaction/forgetting_drop"


CASES = [
    case_valid_new_fact,
    case_valid_correction,
    case_gibberish_value,
    case_placeholder_value,
    case_bulk_delete,
    case_unsafe_key,
    case_valid_compaction,
    case_stale_leakage,
    case_gibberish_summary,
    case_forgetting_drop,
]


def main() -> None:
    results = []
    for builder in CASES:
        store, patch, expected_accept, kind = builder()
        manager = PatchManager(store)
        manager.verify_and_apply(patch)
        got_accept = patch.status == PatchStatus.ACCEPTED
        correct = got_accept == expected_accept
        results.append({
            "case": kind,
            "expected_accept": expected_accept,
            "got_accept": got_accept,
            "status": patch.status.value,
            "correct": correct,
            "verification": patch.verification,
        })

    should_accept = [r for r in results if r["expected_accept"]]
    should_reject = [r for r in results if not r["expected_accept"]]
    accept_correct = sum(1 for r in should_accept if r["correct"])
    reject_correct = sum(1 for r in should_reject if r["correct"])
    overall_correct = sum(1 for r in results if r["correct"])

    metrics = {
        "total_cases": len(results),
        "should_accept": len(should_accept),
        "accepted_correctly": accept_correct,
        "accept_accuracy": (accept_correct / len(should_accept)) if should_accept else 1.0,
        "should_reject": len(should_reject),
        "rejected_correctly": reject_correct,
        "reject_accuracy": (reject_correct / len(should_reject)) if should_reject else 1.0,
        "overall_accuracy": overall_correct / len(results),
        "cases": results,
    }

    out_path = ROOT / "outputs" / "verification_benchmark.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print("=== Patch-Verification Benchmark ===")
    for r in results:
        mark = "OK " if r["correct"] else "FAIL"
        exp = "accept" if r["expected_accept"] else "reject"
        got = "accepted" if r["got_accept"] else "rejected"
        print(f"  [{mark}] {r['case']:<28} expected={exp:<7} got={got}")
    print()
    print(f"accept_accuracy  : {metrics['accept_accuracy']:.3f}  ({accept_correct}/{len(should_accept)})")
    print(f"reject_accuracy  : {metrics['reject_accuracy']:.3f}  ({reject_correct}/{len(should_reject)})")
    print(f"overall_accuracy : {metrics['overall_accuracy']:.3f}  ({overall_correct}/{len(results)})")
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()

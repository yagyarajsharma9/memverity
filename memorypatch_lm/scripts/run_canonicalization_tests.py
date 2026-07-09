"""Canonicalization tests (Task 5).

Verifies `canonicalize_key` on concrete cases and on its invariants
(lowercase, valid segments, <=3 segments, no stopword segments, idempotency,
already-canonical pass-through). Plain asserts; no LLM, no pytest dependency.

Run:

    & "C:/Users/yagya/.conda/envs/ad_research/python.exe" scripts/run_canonicalization_tests.py
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from memorypatch_lm.canonicalize import KEY_STOPWORDS, canonicalize_key, is_canonical

SEGMENT_RE = re.compile(r"^[a-z0-9]+$")

# (raw_key, expected_canonical)
CASES = [
    # Already canonical -> unchanged.
    ("ai.memorypatch.goal", "ai.memorypatch.goal"),
    ("framework.pytorch.version", "framework.pytorch.version"),
    # Case normalization.
    ("AI.MemoryPatch.Goal", "ai.memorypatch.goal"),
    # snake_case phrase -> dotted + capped (first + last two).
    ("memory_controller_for_small_llm_agents", "memory.llm.agents"),
    ("keep_old_memories_archived", "keep.memories.archived"),
    # space phrase.
    ("model qwen size", "model.qwen.size"),
    # hyphens as separators.
    ("model-qwen-size", "model.qwen.size"),
    # stopwords stripped.
    ("the goal of the project", "goal.project"),
    # two-part key stays two parts.
    ("current_city", "current.city"),
    # consecutive duplicate collapse.
    ("user.user.city", "user.city"),
    # junk / punctuation-only -> misc fallback.
    ("...", "misc"),
    ("", "misc"),
]


def main() -> None:
    failures = []
    results = []

    for raw, expected in CASES:
        got = canonicalize_key(raw)
        ok = got == expected
        results.append({"raw": raw, "expected": expected, "got": got, "ok": ok})
        if not ok:
            failures.append(f"case: canonicalize_key({raw!r}) = {got!r}, expected {expected!r}")

    # Invariant checks across all produced keys plus a few extra raw inputs.
    invariant_inputs = [c[0] for c in CASES] + [
        "Some Very Long Noisy Key With Many Words Indeed",
        "A.B.C.D.E.F",
        "goal",
    ]
    for raw in invariant_inputs:
        key = canonicalize_key(raw)
        segments = key.split(".")
        # 1) lowercase
        if key != key.lower():
            failures.append(f"invariant lowercase failed for {raw!r} -> {key!r}")
        # 2) valid segments
        if not all(SEGMENT_RE.match(s) for s in segments):
            failures.append(f"invariant segment-charset failed for {raw!r} -> {key!r}")
        # 3) <= 3 segments
        if len(segments) > 3:
            failures.append(f"invariant max-3-segments failed for {raw!r} -> {key!r}")
        # 4) no stopword segments (unless it was the only content)
        if len(segments) > 1 and any(s in KEY_STOPWORDS for s in segments):
            failures.append(f"invariant no-stopword-segment failed for {raw!r} -> {key!r}")
        # 5) idempotency
        if canonicalize_key(key) != key:
            failures.append(f"invariant idempotency failed for {raw!r} -> {key!r}")
        # 6) is_canonical agrees
        if not is_canonical(key):
            failures.append(f"invariant is_canonical failed for {raw!r} -> {key!r}")

    total_cases = len(CASES)
    passed_cases = sum(1 for r in results if r["ok"])
    summary = {
        "case_total": total_cases,
        "case_passed": passed_cases,
        "invariant_failures": len(failures),
        "all_passed": not failures,
        "cases": results,
        "failures": failures,
    }

    out_path = ROOT / "outputs" / "canonicalization_tests.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("=== Canonicalization Tests ===")
    for r in results:
        mark = "OK " if r["ok"] else "FAIL"
        print(f"  [{mark}] {r['raw']!r:<42} -> {r['got']!r}")
    print()
    print(f"cases passed : {passed_cases}/{total_cases}")
    print(f"invariant failures: {len(failures)}")
    if failures:
        print("\nFAILURES:")
        for f in failures:
            print(f"  - {f}")
    print(f"\nWrote {out_path}")

    if failures or passed_cases != total_cases:
        sys.exit(1)


if __name__ == "__main__":
    main()

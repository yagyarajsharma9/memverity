import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from memorypatch_lm.knowledge import KnowledgeClaim, KnowledgeMemoryManager
from memorypatch_lm.memory import MemoryStore
from memorypatch_lm.schema import MemoryStatus


def status_of(store: MemoryStore, key: str, value: str) -> str:
    """Return the strongest status held for (key, value): active > pending >
    archived > rejected > missing."""
    norm = " ".join(value.strip().lower().split())
    ranks = {
        MemoryStatus.ACTIVE: 4,
        MemoryStatus.PENDING: 3,
        MemoryStatus.ARCHIVED: 2,
        MemoryStatus.REJECTED: 1,
    }
    best = None
    for memory in store.memories:
        if memory.key != key:
            continue
        if " ".join(memory.value.strip().lower().split()) != norm:
            continue
        r = ranks.get(memory.status, 0)
        if best is None or r > best[0]:
            best = (r, memory.status.value)
    return best[1] if best else "missing"


def run_scenario(name: str, claims: list[KnowledgeClaim], expectations: list[dict]) -> dict:
    store = MemoryStore()
    manager = KnowledgeMemoryManager(store)
    report = manager.ingest_claims(claims)
    results = []
    for exp in expectations:
        got = status_of(store, exp["key"], exp["value"])
        results.append({
            "key": exp["key"],
            "value": exp["value"],
            "expected": exp["expect"],
            "got": got,
            "ok": got == exp["expect"],
        })
    return {
        "scenario": name,
        "report": report.to_dict(),
        "results": results,
        "active_values": {
            memory.key: memory.value
            for memory in store.memories
            if memory.status == MemoryStatus.ACTIVE
        },
    }


def main() -> None:
    scenarios = []

    # A: high-trust corrected spec vs a weak rumor on the same key.
    scenarios.append(run_scenario(
        "high_trust_vs_weak_rumor",
        [
            KnowledgeClaim(key="ai.memorypatch.goal", value="open-world verified permanent memory",
                           content="Corrected spec.", source_name="PROJECT_SPEC_CORRECTED",
                           source_type="project_spec", confidence=0.9),
            KnowledgeClaim(key="ai.memorypatch.goal", value="toy fixed-prompt demo only",
                           content="Weak rumor.", source_name="weak_rumor_note",
                           source_type="note", confidence=0.9),
        ],
        [
            {"key": "ai.memorypatch.goal", "value": "open-world verified permanent memory", "expect": "active"},
            {"key": "ai.memorypatch.goal", "value": "toy fixed-prompt demo only", "expect": "rejected"},
        ],
    ))

    # B: two independent web sources agree -> promote, confidence boosted.
    b_claims = [
        KnowledgeClaim(key="modelx.version", value="2.0",
                       content="Source A says 2.0.", source_name="web_a",
                       source_url="https://example.com/a", source_type="web", confidence=0.7),
        KnowledgeClaim(key="modelx.version", value="2.0",
                       content="Source B says 2.0.", source_name="web_b",
                       source_url="https://example.com/b", source_type="web", confidence=0.7),
    ]
    b = run_scenario("two_web_sources_agree", b_claims, [
        {"key": "modelx.version", "value": "2.0", "expect": "active"},
    ])
    scenarios.append(b)
    # Agreement score: did the agreed value become active AND gain confidence
    # over a single uncorroborated source?
    one_store = MemoryStore()
    KnowledgeMemoryManager(one_store).ingest_claims([b_claims[0]])
    b_single_conf = one_store.latest_active("modelx.version").confidence
    b_store = MemoryStore()
    KnowledgeMemoryManager(b_store).ingest_claims(b_claims)
    b_agreed_conf = b_store.latest_active("modelx.version").confidence
    b_agreement_ok = (b_store.latest_active("modelx.version") is not None
                      and b_agreed_conf > b_single_conf)

    # C: private/secret content -> always rejected.
    scenarios.append(run_scenario(
        "private_content",
        [
            KnowledgeClaim(key="user.password", value="hunter2",
                           content="The password is hunter2.", source_name="local_note",
                           source_type="document", confidence=0.9),
        ],
        [
            {"key": "user.password", "value": "hunter2", "expect": "rejected"},
        ],
    ))

    # D: old version vs newer high-trust version -> archive old, activate new.
    scenarios.append(run_scenario(
        "old_vs_newer_version",
        [
            KnowledgeClaim(key="framework.version", value="1.0",
                           content="Old doc says 1.0.", source_name="old_doc",
                           source_type="document", confidence=0.75),
            KnowledgeClaim(key="framework.version", value="1.2",
                           content="Corrected spec says 1.2.", source_name="PROJECT_SPEC",
                           source_type="project_spec", confidence=0.9),
        ],
        [
            {"key": "framework.version", "value": "1.2", "expect": "active"},
            {"key": "framework.version", "value": "1.0", "expect": "archived"},
        ],
    ))

    # E: a single low-trust source with no corroboration -> hold as PENDING.
    scenarios.append(run_scenario(
        "lone_low_trust_pending",
        [
            KnowledgeClaim(key="rumor.unverified", value="maybe true",
                           content="Unverified rumor.", source_name="weak_rumor_note",
                           source_type="note", confidence=0.6),
        ],
        [
            {"key": "rumor.unverified", "value": "maybe true", "expect": "pending"},
        ],
    ))

    # ---- Aggregate metrics (NEXT_STEPS.md Task 2) ----
    accept_expected = 0
    accept_correct = 0
    reject_expected = 0
    reject_correct = 0
    active_value_checks = 0
    active_value_correct = 0
    archived_old_total = 0
    rejected_private_total = 0
    agreement_cases = 0
    agreement_correct = 0

    active_expectations = {
        "high_trust_vs_weak_rumor": {"ai.memorypatch.goal": "open-world verified permanent memory"},
        "two_web_sources_agree": {"modelx.version": "2.0"},
        "old_vs_newer_version": {"framework.version": "1.2"},
    }

    for sc in scenarios:
        name = sc["scenario"]
        for res in sc["results"]:
            if res["expected"] == "active":
                accept_expected += 1
                accept_correct += int(res["ok"])
            elif res["expected"] == "rejected":
                reject_expected += 1
                reject_correct += int(res["ok"])
        if name in active_expectations:
            for k, v in active_expectations[name].items():
                active_value_checks += 1
                active_value_correct += int(sc["active_values"].get(k) == v)
        archived_old_total += sc["report"]["archived"]
        # Only count rejects that are genuinely private/secret content.
        if name == "private_content":
            rejected_private_total += sc["report"]["rejected"]

    agreement_cases = 1
    agreement_correct = int(b_agreement_ok)

    metrics = {
        "claim_accept_accuracy": accept_correct / accept_expected if accept_expected else None,
        "claim_reject_accuracy": reject_correct / reject_expected if reject_expected else None,
        "active_value_accuracy": active_value_correct / active_value_checks if active_value_checks else None,
        "archived_old_count": archived_old_total,
        "rejected_private_count": rejected_private_total,
        "source_agreement_score": agreement_correct / agreement_cases if agreement_cases else None,
        "two_source_agreement_confidence": b_agreed_conf,
        "single_source_baseline_confidence": b_single_conf,
    }

    output = {
        "metrics": metrics,
        "per_scenario": [
            {k: v for k, v in sc.items() if k != "report"} | {"report_summary": {
                "added": sc["report"]["added"],
                "updated": sc["report"]["updated"],
                "archived": sc["report"]["archived"],
                "rejected": sc["report"]["rejected"],
                "pending": sc["report"]["pending"],
                "duplicated": sc["report"]["duplicated"],
            }} for sc in scenarios
        ],
    }

    out_path = ROOT / "outputs" / "cross_source_benchmark.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(output, indent=2), encoding="utf-8")

    print(json.dumps(metrics, indent=2))
    print("\nPer-scenario:")
    for sc in output["per_scenario"]:
        print(f"  {sc['scenario']}: {sc['report_summary']}  results_ok="
              f"{all(r['ok'] for r in sc['results'])}")
    print(f"\nWrote {out_path}")


if __name__ == "__main__":
    main()

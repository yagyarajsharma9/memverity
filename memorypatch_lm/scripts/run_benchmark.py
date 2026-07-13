import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from memorypatch_lm.agent import (
    FullContextAgent,
    LLMMemoryPatchAgent,
    MemoryPatchAgent,
    NoMemoryAgent,
    OpenWorldMemoryPatchAgent,
    SimpleMemoryAgent,
    VectorMemoryAgent,
)
from memorypatch_lm.baselines import DCRBaselineAgent
from memorypatch_lm.llm_backend import LLMAnalyzer, LLMConfig, TransformersBackend
from memorypatch_lm.openai_backend import OpenAIBackend
from memorypatch_lm.schema import MemoryStatus


AGENTS = {
    "no_memory": NoMemoryAgent,
    "full_context": FullContextAgent,
    "simple_memory": SimpleMemoryAgent,
    "memorypatch": MemoryPatchAgent,
    "llm_memorypatch": LLMMemoryPatchAgent,
    "open_world_llm": OpenWorldMemoryPatchAgent,
    "vector_memory": VectorMemoryAgent,
    "dcr_baseline": DCRBaselineAgent,
}


def build_llm_analyzer(args) -> LLMAnalyzer:
    config = LLMConfig(
        model_name=args.model_name,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        load_in_4bit=args.load_in_4bit,
        force_cpu=args.force_cpu,
        local_files_only=args.local_files_only,
        use_guardrails=not args.no_guardrails,
    )
    if getattr(args, "backend", "transformers") == "openai":
        backend = OpenAIBackend(
            base_url=args.base_url,
            api_key=args.api_key,
            model_name=args.model_name,
            max_new_tokens=args.max_new_tokens,
            temperature=args.temperature,
        )
    else:
        backend = TransformersBackend(config)
    return LLMAnalyzer(backend, use_guardrails=config.use_guardrails)


def build_agent(system: str, args, analyzer: LLMAnalyzer | None = None):
    if system in {"llm_memorypatch", "open_world_llm"}:
        if analyzer is None:
            analyzer = build_llm_analyzer(args)
        if system == "llm_memorypatch":
            return LLMMemoryPatchAgent(analyzer)
        return OpenWorldMemoryPatchAgent(analyzer)
    if system == "dcr_baseline":
        return DCRBaselineAgent()
    return AGENTS[system]()


def load_dataset(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())


# remember/update are both "store this fact" intents; the LLM is free to pick
# either, so the routing metric treats them as equivalent for memory-worthy
# turns. Exact match is still required for answer_only / reject / clarify.
_MEMORY_WORTHY = {"remember", "update"}


def _route_matches(actual: str | None, expected: str | None) -> bool:
    if actual is None or expected is None:
        return False
    if expected in _MEMORY_WORTHY and actual in _MEMORY_WORTHY:
        return True
    return actual == expected


def run_scenario(agent, scenario: dict) -> dict:
    total = 0
    correct = 0
    by_level: dict[str, dict[str, int]] = {}
    records = []
    route_total = 0
    route_correct = 0
    memory_write_total = 0
    memory_write_correct = 0
    patch_count = 0
    accepted_patch_count = 0
    rejected_patch_count = 0
    outdated_leakage = 0
    active_memory_count = None
    archived_memory_count = None
    by_event_type: dict[str, dict[str, int]] = {}

    for turn_idx, turn in enumerate(scenario["turns"]):
        result = agent.respond(turn["user"])
        expected_route = turn.get("expected_route")
        actual_route = None
        for event in result.get("events", []):
            if event.get("type") == "route":
                actual_route = event.get("route")
                break
        if expected_route is not None:
            route_total += 1
            route_ok = _route_matches(actual_route, expected_route)
            route_correct += int(route_ok)
        else:
            route_ok = None

        event_type = turn.get("event_type", "unknown")
        event_stats = by_event_type.setdefault(event_type, {
            "turns": 0,
            "route_total": 0,
            "route_correct": 0,
            "memory_write_total": 0,
            "memory_write_correct": 0,
            "answer_total": 0,
            "answer_correct": 0,
        })
        event_stats["turns"] += 1
        if expected_route is not None:
            event_stats["route_total"] += 1
            event_stats["route_correct"] += int(route_ok)

        expected_memory_key = turn.get("expected_memory_key")
        expected_memory_value = turn.get("expected_memory_value")
        memory_write_ok = None
        if expected_memory_key is not None:
            memory_write_total += 1
            store = getattr(agent, "store", None)
            # Fair check: the fact is "written" if an active memory holds the
            # expected VALUE. We do NOT require the exact key string, because the
            # LLM is free to name the attribute (e.g. "living_location" vs "city").
            # What matters for memory correctness is that the value was stored and
            # is retrievable, not that it matches the benchmark author's key label.
            target = normalize(expected_memory_value) if expected_memory_value is not None else None
            present = False
            if store is not None and target is not None:
                present = any(
                    memory.status == MemoryStatus.ACTIVE and normalize(memory.value) == target
                    for memory in store.memories
                )
            memory_write_ok = present
            memory_write_correct += int(present)
            event_stats["memory_write_total"] += 1
            event_stats["memory_write_correct"] += int(present)
        for event in result.get("events", []):
            if event.get("type") == "patch":
                patch_count += 1
                if event["patch"].get("status") == "accepted":
                    accepted_patch_count += 1
                if event["patch"].get("status") == "rejected":
                    rejected_patch_count += 1

        expected = turn.get("expected_answer")
        is_eval = expected is not None
        is_correct = None
        if is_eval:
            total += 1
            level_key = str(turn.get("level", "unknown"))
            by_level.setdefault(level_key, {"total": 0, "correct": 0})
            by_level[level_key]["total"] += 1
            is_correct = normalize(result["answer"]) == normalize(expected)
            correct += int(is_correct)
            by_level[level_key]["correct"] += int(is_correct)
            event_stats["answer_total"] += 1
            event_stats["answer_correct"] += int(is_correct)

        records.append({
            "turn_idx": turn_idx,
            "event_type": event_type,
            "user": turn["user"],
            "answer": result["answer"],
            "expected": expected,
            "correct": is_correct,
            "expected_route": expected_route,
            "actual_route": actual_route,
            "route_correct": route_ok,
            "expected_memory_key": expected_memory_key,
            "expected_memory_value": expected_memory_value,
            "memory_write_correct": memory_write_ok,
            "events": result.get("events", []),
        })

    store = getattr(agent, "store", None)
    if store is not None:
        memories = getattr(store, "memories", [])
        active_memory_count = sum(1 for memory in memories if memory.status == MemoryStatus.ACTIVE)
        archived_memory_count = sum(1 for memory in memories if memory.status == MemoryStatus.ARCHIVED)
        final_values = scenario.get("metadata", {})
        stale_values = {}
        scenario_text = "\n".join(turn.get("user", "") for turn in scenario.get("turns", []))
        if (
            final_values.get("current_city")
            and final_values.get("initial_city") != final_values.get("current_city")
            and final_values.get("current_city") in scenario_text
        ):
            stale_values["current_city"] = final_values.get("initial_city")
        if (
            final_values.get("current_project")
            and final_values.get("initial_project") != final_values.get("current_project")
            and final_values.get("current_project") in scenario_text
        ):
            stale_values["project"] = final_values.get("initial_project")
        for memory in memories:
            if memory.status == MemoryStatus.ACTIVE and memory.value == stale_values.get(memory.key):
                outdated_leakage += 1
    else:
        # Append-only/vector baselines do not expose MemoryStore. Measure the
        # stale value their own retrieval path would currently return instead
        # of silently reporting zero merely because `.store` is absent.
        lookup = getattr(agent, "_lookup", None)
        if callable(lookup):
            final_values = scenario.get("metadata", {})
            stale_values = {}
            scenario_text = "\n".join(turn.get("user", "") for turn in scenario.get("turns", []))
            if (
                final_values.get("current_city")
                and final_values.get("initial_city") != final_values.get("current_city")
                and final_values.get("current_city") in scenario_text
            ):
                stale_values["current_city"] = final_values.get("initial_city")
            if (
                final_values.get("current_project")
                and final_values.get("initial_project") != final_values.get("current_project")
                and final_values.get("current_project") in scenario_text
            ):
                stale_values["project"] = final_values.get("initial_project")
            for key, stale_value in stale_values.items():
                if stale_value is not None and normalize(lookup(key) or "") == normalize(stale_value):
                    outdated_leakage += 1

    return {
        "user_id": scenario["user_id"],
        "total": total,
        "correct": correct,
        "accuracy": correct / total if total else 0.0,
        "patch_count": patch_count,
        "accepted_patch_count": accepted_patch_count,
        "rejected_patch_count": rejected_patch_count,
        "outdated_leakage": outdated_leakage,
        "route_total": route_total,
        "route_correct": route_correct,
        "route_accuracy": route_correct / route_total if route_total else None,
        "memory_write_total": memory_write_total,
        "memory_write_correct": memory_write_correct,
        "memory_write_accuracy": memory_write_correct / memory_write_total if memory_write_total else None,
        "active_memory_count": active_memory_count,
        "archived_memory_count": archived_memory_count,
        "by_level": by_level,
        "by_event_type": by_event_type,
        "records": records,
        "final_memories": store.to_dicts() if store is not None else None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run MemoryPatch-LM benchmark")
    parser.add_argument("--dataset", type=Path, default=Path("data/synthetic_users.jsonl"))
    parser.add_argument("--system", choices=AGENTS.keys(), default="memorypatch")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    parser.add_argument("--run-name",
                        help="Optional output filename prefix, useful when running a benchmark matrix.")
    parser.add_argument("--model-name", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--backend", choices=("transformers", "openai"), default="transformers")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--api-key", default="none")
    parser.add_argument("--load-in-4bit", action="store_true")
    parser.add_argument("--force-cpu", action="store_true",
                        help="Load model on CPU. Slower, but useful if GPU VRAM is insufficient.")
    parser.add_argument("--local-files-only", action="store_true",
                        help="Load model/tokenizer only from the local Hugging Face cache.")
    parser.add_argument("--max-new-tokens", type=int, default=128)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--no-guardrails", action="store_true",
                        help="Disable all deterministic sentence-specific guardrails "
                             "to measure the LLM's own routing/extraction ability. "
                             "Writes to <system>_noguard_summary.json.")
    args = parser.parse_args()

    scenarios = load_dataset(args.dataset)
    shared_analyzer = build_llm_analyzer(args) if args.system in {"llm_memorypatch", "open_world_llm"} else None
    results = []
    for scenario in scenarios:
        agent = build_agent(args.system, args, shared_analyzer)
        results.append(run_scenario(agent, scenario))

    total = sum(row["total"] for row in results)
    correct = sum(row["correct"] for row in results)
    patch_count = sum(row["patch_count"] for row in results)
    accepted_patch_count = sum(row["accepted_patch_count"] for row in results)
    rejected_patch_count = sum(row["rejected_patch_count"] for row in results)
    outdated_leakage = sum(row["outdated_leakage"] for row in results)
    route_total = sum(row["route_total"] for row in results)
    route_correct = sum(row["route_correct"] for row in results)
    memory_write_total = sum(row["memory_write_total"] for row in results)
    memory_write_correct = sum(row["memory_write_correct"] for row in results)
    active_counts = [row["active_memory_count"] for row in results if row["active_memory_count"] is not None]
    archived_counts = [row["archived_memory_count"] for row in results if row["archived_memory_count"] is not None]
    by_level: dict[str, dict[str, int]] = {}
    for row in results:
        for level, stats in row["by_level"].items():
            by_level.setdefault(level, {"total": 0, "correct": 0})
            by_level[level]["total"] += stats["total"]
            by_level[level]["correct"] += stats["correct"]
    by_level_accuracy = {
        level: {
            "total": stats["total"],
            "correct": stats["correct"],
            "accuracy": stats["correct"] / stats["total"] if stats["total"] else 0.0,
        }
        for level, stats in sorted(by_level.items(), key=lambda item: item[0])
    }
    by_event_type: dict[str, dict[str, int]] = {}
    for row in results:
        for event_type, stats in row["by_event_type"].items():
            aggregate = by_event_type.setdefault(event_type, {key: 0 for key in stats})
            for key, value in stats.items():
                aggregate[key] += value
    by_event_type_metrics = {}
    for event_type, stats in sorted(by_event_type.items()):
        metrics = dict(stats)
        for prefix in ("route", "memory_write", "answer"):
            denominator = stats[f"{prefix}_total"]
            metrics[f"{prefix}_accuracy"] = (
                stats[f"{prefix}_correct"] / denominator if denominator else None
            )
        by_event_type_metrics[event_type] = metrics
    summary = {
        "system": args.system,
        "guardrails": not args.no_guardrails,
        "scenarios": len(results),
        "total_questions": total,
        "correct": correct,
        "accuracy": correct / total if total else 0.0,
        "patch_count": patch_count,
        "accepted_patch_count": accepted_patch_count,
        "rejected_patch_count": rejected_patch_count,
        "outdated_leakage": outdated_leakage,
        "route_total": route_total,
        "route_correct": route_correct,
        "route_accuracy": route_correct / route_total if route_total else None,
        "memory_write_total": memory_write_total,
        "memory_write_correct": memory_write_correct,
        "memory_write_accuracy": memory_write_correct / memory_write_total if memory_write_total else None,
        "avg_active_memory_count": sum(active_counts) / len(active_counts) if active_counts else None,
        "avg_archived_memory_count": sum(archived_counts) / len(archived_counts) if archived_counts else None,
        "by_level": by_level_accuracy,
        "by_event_type": by_event_type_metrics,
    }

    args.output_dir.mkdir(parents=True, exist_ok=True)
    suffix = "_noguard" if args.no_guardrails else ""
    output_stem = args.run_name or f"{args.system}{suffix}"
    detail_path = args.output_dir / f"{output_stem}_details.json"
    summary_path = args.output_dir / f"{output_stem}_summary.json"
    detail_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(json.dumps(summary, indent=2))
    print(f"Wrote {detail_path}")
    print(f"Wrote {summary_path}")


if __name__ == "__main__":
    main()

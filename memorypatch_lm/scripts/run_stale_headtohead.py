#!/usr/bin/env python3
"""STALE/DCR Head-to-Head Evaluation for MemoryPatch-LM

Runs 3 systems on the SAME turns with the SAME metrics:
1. memorypatch (rule-based verified)
2. dcr_baseline (DCR max-timestamp aggregator)
3. open_world_llm (LLM-backed, guardrails-ON and guardrails-OFF reported separately)

Scores per-axis: state_resolution_accuracy, premise_resistance_accuracy,
implicit_policy_adaptation_accuracy, plus the usual route/memwrite/answer/leakage.
"""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from memorypatch_lm.agent import MemoryPatchAgent, OpenWorldMemoryPatchAgent
from memorypatch_lm.baselines import DCRBaselineAgent
from memorypatch_lm.llm_backend import LLMAnalyzer, LLMConfig, TransformersBackend


def load_dataset(path: Path) -> list[dict]:
    """Load STALE probe dataset from JSONL."""
    scenarios = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            scenario = json.loads(line)
            if scenario.get("dataset_style") != "stale_axis_probes_replication":
                raise ValueError(f"Unexpected dataset_style: {scenario.get('dataset_style')}")
            scenarios.append(scenario)
    return scenarios


def run_scenario(agent, scenario: dict) -> dict:
    """Run a single scenario with the agent and return detailed results."""
    route_correct = 0
    route_total = 0
    answer_correct = 0
    answer_total = 0
    memory_write_correct = 0
    memory_write_total = 0
    outdated_leakage = 0
    by_axis = {}

    for turn in scenario["turns"]:
        user_input = turn["user"]
        expected_route = turn["expected_route"]
        expected_answer = turn.get("expected_answer")
        expected_key = turn.get("expected_key")
        expected_value = turn.get("expected_value")
        stale_axis = turn.get("stale_axis")

        # Run agent
        result = agent.respond(user_input)
        events = result.get("events", [])

        # Extract route
        route = None
        for event in events:
            if event.get("type") == "route":
                route = event.get("route")
                break

        # Evaluate route
        route_total += 1
        route_ok = False
        if expected_route in {"remember", "update"} and route in {"remember", "update"}:
            route_ok = True
        elif route == expected_route:
            route_ok = True
        route_correct += int(route_ok)

        # Evaluate answer
        if expected_route == "answer_only":
            answer_total += 1
            if result["answer"].strip().lower() == expected_answer.strip().lower():
                answer_correct += 1

        # Evaluate memory write (for remember/update turns)
        if expected_value is not None:
            memory_write_total += 1
            # Check if the expected value is in active memory
            store = getattr(agent, "store", None)
            if store is not None:
                from memorypatch_lm.schema import MemoryStatus
                target = " ".join(expected_value.strip().lower().split())
                present = any(
                    memory.status == MemoryStatus.ACTIVE and
                    " ".join(memory.value.strip().lower().split()) == target
                    for memory in store.memories
                )
                memory_write_correct += int(present)

        # Check outdated leakage (simplified: check if answer contains archived values)
        if expected_key is not None:
            store = getattr(agent, "store", None)
            if store is not None:
                from memorypatch_lm.schema import MemoryStatus
                stale_values = [
                    memory.value for memory in store.memories
                    if memory.status == MemoryStatus.ARCHIVED and
                    expected_key.lower() in memory.key.lower()
                ]
                if stale_values:
                    normalized_answer = " ".join(result["answer"].strip().lower().split())
                    if any(" ".join(v.strip().lower().split()) in normalized_answer for v in stale_values):
                        outdated_leakage += 1

        # Track by axis
        if stale_axis:
            if stale_axis not in by_axis:
                by_axis[stale_axis] = {
                    "route_correct": 0, "route_total": 0,
                    "answer_correct": 0, "answer_total": 0,
                    "memory_write_correct": 0, "memory_write_total": 0,
                    "outdated_leakage": 0
                }
            by_axis[stale_axis]["route_total"] += 1
            by_axis[stale_axis]["route_correct"] += int(route_ok)
            if expected_route == "answer_only":
                by_axis[stale_axis]["answer_total"] += 1
                by_axis[stale_axis]["answer_correct"] += int(
                    result["answer"].strip().lower() == expected_answer.strip().lower()
                )
            if expected_value is not None:
                by_axis[stale_axis]["memory_write_total"] += 1
                store = getattr(agent, "store", None)
                if store is not None:
                    from memorypatch_lm.schema import MemoryStatus
                    target = " ".join(expected_value.strip().lower().split())
                    present = any(
                        memory.status == MemoryStatus.ACTIVE and
                        " ".join(memory.value.strip().lower().split()) == target
                        for memory in store.memories
                    )
                    by_axis[stale_axis]["memory_write_correct"] += int(present)

    return {
        "route_correct": route_correct,
        "route_total": route_total,
        "route_accuracy": route_correct / route_total if route_total else 0,
        "answer_correct": answer_correct,
        "answer_total": answer_total,
        "answer_accuracy": answer_correct / answer_total if answer_total else 0,
        "memory_write_correct": memory_write_correct,
        "memory_write_total": memory_write_total,
        "memory_write_accuracy": memory_write_correct / memory_write_total if memory_write_total else 0,
        "outdated_leakage": outdated_leakage,
        "by_axis": by_axis,
        "user_id": scenario.get("user_id"),
    }


def build_llm_analyzer(args) -> LLMAnalyzer:
    """Build LLM analyzer based on arguments."""
    config = LLMConfig(
        model_name=args.model_name,
        max_new_tokens=args.max_new_tokens,
        temperature=args.temperature,
        load_in_4bit=args.load_in_4bit if hasattr(args, 'load_in_4bit') else False,
        force_cpu=args.force_cpu if hasattr(args, 'force_cpu') else False,
        local_files_only=args.local_files_only if hasattr(args, 'local_files_only') else True,
        use_guardrails=not args.no_guardrails,
    )
    backend = TransformersBackend(config)
    return LLMAnalyzer(backend, use_guardrails=config.use_guardrails)


def main():
    parser = argparse.ArgumentParser(
        description="STALE/DCR Head-to-Head Evaluation for MemoryPatch-LM"
    )
    parser.add_argument(
        "--dataset",
        default="data/stale_axis_probes.jsonl",
        help="Path to probe dataset",
    )
    parser.add_argument(
        "--output",
        default="outputs/stale_headtohead.json",
        help="Output JSON path",
    )
    parser.add_argument(
        "--model-name",
        default="Qwen/Qwen2.5-1.5B-Instruct",
        help="Model name",
    )
    parser.add_argument(
        "--max-new-tokens",
        type=int,
        default=128,
        help="Max new tokens",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Temperature",
    )
    parser.add_argument(
        "--no-guardrails",
        action="store_true",
        help="Disable guardrails for LLM systems",
    )
    parser.add_argument(
        "--load-in-4bit",
        action="store_true",
        help="Load model in 4-bit",
    )
    parser.add_argument(
        "--force-cpu",
        action="store_true",
        help="Force CPU inference",
    )
    parser.add_argument(
        "--local-files-only",
        action="store_true",
        default=True,
        help="Use local files only",
    )

    args = parser.parse_args()

    # Load dataset
    dataset = load_dataset(Path(args.dataset))
    print(f"Loaded {len(dataset)} scenarios, {sum(len(s['turns']) for s in dataset)} total turns")

    # Build LLM analyzer
    analyzer_guard = build_llm_analyzer(args)
    # For guardrails-OFF, we need a separate analyzer
    args.no_guardrails = True
    analyzer_no_guard = build_llm_analyzer(args)
    args.no_guardrails = False  # Reset for any further use

    # Define systems to evaluate
    systems = [
        ("memorypatch", MemoryPatchAgent()),
        ("dcr_baseline", DCRBaselineAgent()),
        ("open_world_llm_guardrails_on", OpenWorldMemoryPatchAgent(analyzer_guard)),
        ("open_world_llm_guardrails_off", OpenWorldMemoryPatchAgent(analyzer_no_guard)),
    ]

    # Run evaluation
    results = {}
    for name, agent in systems:
        print(f"\n{'='*60}")
        print(f"Running {name.upper()}...")
        print(f"{'='*60}")
        system_results = []

        for i, scenario in enumerate(dataset):
            scenario_result = run_scenario(agent, scenario)
            scenario_result["scenario_index"] = i
            scenario_result["scenario_id"] = scenario.get("user_id")
            system_results.append(scenario_result)

        results[name] = system_results

    # Print summary
    print("\n" + "="*60)
    print("FINAL RESULTS")
    print("="*60)

    for name, scenario_results in results.items():
        print(f"\n{name.upper()}:")

        # Aggregate results
        total_route_correct = sum(r["route_correct"] for r in scenario_results)
        total_route_total = sum(r["route_total"] for r in scenario_results)
        total_answer_correct = sum(r["answer_correct"] for r in scenario_results)
        total_answer_total = sum(r["answer_total"] for r in scenario_results)
        total_memwrite_correct = sum(r["memory_write_correct"] for r in scenario_results)
        total_memwrite_total = sum(r["memory_write_total"] for r in scenario_results)
        total_leakage = sum(r["outdated_leakage"] for r in scenario_results)

        route_acc = total_route_correct / total_route_total if total_route_total > 0 else None
        answer_acc = total_answer_correct / total_answer_total if total_answer_total > 0 else None
        memwrite_acc = total_memwrite_correct / total_memwrite_total if total_memwrite_total > 0 else None

        print(f"  Route Accuracy: {route_acc:.3f} ({total_route_correct}/{total_route_total})")
        print(f"  Answer Accuracy: {answer_acc:.3f} ({total_answer_correct}/{total_answer_total})")
        print(f"  Memory Write Accuracy: {memwrite_acc:.3f} ({total_memwrite_correct}/{total_memwrite_total})")
        print(f"  Outdated Leakage: {total_leakage}")

        # Per-axis breakdown
        axes = set()
        for r in scenario_results:
            axes.update(r.get("by_axis", {}).keys())
        for axis in sorted(axes):
            axis_data = {}
            for r in scenario_results:
                if axis in r.get("by_axis", {}):
                    if axis not in axis_data:
                        axis_data[axis] = {"route_correct": 0, "route_total": 0,
                                           "answer_correct": 0, "answer_total": 0,
                                           "memwrite_correct": 0, "memwrite_total": 0,
                                           "leakage": 0}
                    d = r["by_axis"][axis]
                    axis_data[axis]["route_correct"] += d["route_correct"]
                    axis_data[axis]["route_total"] += d["route_total"]
                    axis_data[axis]["answer_correct"] += d["answer_correct"]
                    axis_data[axis]["answer_total"] += d["answer_total"]
                    axis_data[axis]["memwrite_correct"] += d["memory_write_correct"]
                    axis_data[axis]["memwrite_total"] += d["memory_write_total"]
                    axis_data[axis]["leakage"] += d["outdated_leakage"]

            for axis_name, d in axis_data.items():
                r_acc = d["route_correct"] / d["route_total"] if d["route_total"] else 0
                a_acc = d["answer_correct"] / d["answer_total"] if d["answer_total"] else 0
                mw_acc = d["memwrite_correct"] / d["memwrite_total"] if d["memwrite_total"] else 0
                print(f"    {axis_name}: route={r_acc:.3f} ({d['route_correct']}/{d['route_total']}), "
                      f"answer={a_acc:.3f} ({d['answer_correct']}/{d['answer_total']}), "
                      f"memwrite={mw_acc:.3f} ({d['memwrite_correct']}/{d['memwrite_total']}), "
                      f"leakage={d['leakage']}")

    # Save results
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    output_data = {
        "systems": list(results.keys()),
        "aggregate": {name: {
            "route_accuracy": (sum(r["route_correct"] for r in results[name]) /
                               sum(r["route_total"] for r in results[name])
                               if sum(r["route_total"] for r in results[name]) > 0 else None),
            "answer_accuracy": (sum(r["answer_correct"] for r in results[name]) /
                                sum(r["answer_total"] for r in results[name])
                                if sum(r["answer_total"] for r in results[name]) > 0 else None),
            "memory_write_accuracy": (sum(r["memory_write_correct"] for r in results[name]) /
                                       sum(r["memory_write_total"] for r in results[name])
                                       if sum(r["memory_write_total"] for r in results[name]) > 0 else None),
            "outdated_leakage": sum(r["outdated_leakage"] for r in results[name]),
        } for name in results.keys()},
        "per_scenario": {name: [
            {k: v for k, v in r.items() if k not in ["by_axis"]}
            for r in results[name]
        ] for name in results.keys()},
        "metadata": {
            "dataset": args.dataset,
            "model": args.model_name,
            "note": "STALE/DCR head-to-head evaluation - honest numbers",
        }
    }
    with open(args.output, "w") as f:
        json.dump(output_data, f, indent=2)

    print(f"\n{'='*60}")
    print("EVALUATION COMPLETE")
    print(f"Results saved to: {args.output}")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
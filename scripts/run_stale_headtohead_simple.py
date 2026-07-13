#!/usr/bin/env python3
"""Simple STALE/DCR head-to-head evaluation for paper results."""

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(SRC))

from memorypatch_lm.agent import MemoryPatchAgent, OpenWorldMemoryPatchAgent
from memorypatch_lm.baselines import DCRBaselineAgent
from memorypatch_lm.llm_backend import LLMAnalyzer
from memorypatch_lm.llm_backend import LLMConfig, TransformersBackend
def load_dataset(path):
    """Load STALE probe dataset."""
    with open(path, "r") as f:
        return [json.loads(line) for line in f if line.strip()]
def run_scenario(agent, scenario):
    """Run a single scenario with the agent."""
    route_correct = 0
    route_total = 0
    answer_correct = 0
    answer_total = 0

    for turn in scenario["turns"]:
        user_input = turn["user"]
        expected_route = turn["expected_route"]
        expected_answer = turn.get("expected_answer")

        # Run agent
        result = agent.respond(user_input)
        events = result.get("events", [])

        # Extract route from events
        route = None
        for event in events:
            if event.get("type") == "route":
                route = event.get("route")
                break

        # Evaluate route
        route_total += 1
        if expected_route in {"remember", "update"} and route in {"remember", "update"}:
            route_correct += 1
        elif route == expected_route:
            route_correct += 1

        # Evaluate answer if expected
        if expected_route == "answer_only":
            answer_total += 1
            if result["answer"].strip().lower() == expected_answer.strip().lower():
                answer_correct += 1

    return {
        "route_correct": route_correct,
        "route_total": route_total,
        "answer_correct": answer_correct,
        "answer_total": answer_total,
        "stale_axis": turn.get("stale_axis"),
        "user_id": scenario.get("user_id"),
    }
def build_llm_analyzer(args):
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

    args = parser.parse_args()

    # Load dataset
    dataset = load_dataset(Path(args.dataset))
    print(f"Loaded {len(dataset)} scenarios")

    # Build analyzer
    analyzer = build_llm_analyzer(args)

    # Define systems to evaluate
    systems = [
        ("memorypatch", MemoryPatchAgent()),
        ("dcr_baseline", DCRBaselineAgent()),
        ("open_world_llm_guardrails_on", OpenWorldMemoryPatchAgent(analyzer)),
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
        total_answer_correct = sum(r["answer_correct"] for r in scenario_results if r["answer_total"] > 0)
        total_answer_total = sum(r["answer_total"] for r in scenario_results)

        route_acc = total_route_correct / total_route_total if total_route_total > 0 else None
        answer_acc = total_answer_correct / total_answer_total if total_answer_total > 0 else None

        print(f"  Route Accuracy: {route_acc:.3f} ({total_route_correct}/{total_route_total})")
        print(f"  Answer Accuracy: {answer_acc:.3f} ({total_answer_correct}/{total_answer_total})")

    # Save results
    Path(args.output).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output, "w") as f:
        json.dump({
            "systems": list(results.keys()),
            "aggregate": {name: {
                "route_accuracy": (sum(r["route_correct"] for r in results[name]) /
                                   sum(r["route_total"] for r in results[name])
                                   if sum(r["route_total"] for r in results[name]) > 0 else None),
                "answer_accuracy": (sum(r["answer_correct"] for r in results[name] if r["answer_total"] > 0) /
                                      sum(r["answer_total"] for r in results[name])
                                      if sum(r["answer_total"] for r in results[name]) > 0 else None),
            } for name in results.keys()},
            "metadata": {
                "dataset": args.dataset,
                "model": args.model_name,
                "note": "STALE/DCR head-to-head evaluation",
            }
        }, f, indent=2)

    print(f"\n{'='*60}")
    print("EVALUATION COMPLETE")
    print(f"Results saved to: {args.output}")
if __name__ == "__main__":
    main()

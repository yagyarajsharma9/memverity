from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SRC))

from memorypatch_lm.llm_backend import LLMAnalyzer
from memorypatch_lm.schema import MemoryStatus
from scripts.run_benchmark import build_agent, build_llm_analyzer


_MEMORY_ROUTES = {"remember", "update"}
_KEY_ALIASES = {
    "name": {"name", "preferred_name", "nickname"},
    "current_city": {"current_city", "city", "location", "current_location", "residence", "living_location"},
    "job": {"job", "role", "occupation", "profession", "work"},
    "preference": {"preference", "preferences", "favorite", "likes"},
    "project": {"project", "current_project", "project_name", "title"},
}


def normalize(text: str) -> str:
    return " ".join(text.strip().lower().split())


def load_dataset(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            if not line.strip():
                continue
            row = json.loads(line)
            if row.get("dataset_style") != "handcrafted-realistic":
                raise ValueError(f"Line {line_number} is not labeled handcrafted-realistic.")
            rows.append(row)
    return rows


def route_matches(actual: str | None, expected: str | None) -> bool:
    if actual is None or expected is None:
        return False
    if expected in _MEMORY_ROUTES and actual in _MEMORY_ROUTES:
        return True
    return actual == expected


def actual_route(result: dict) -> str | None:
    for event in result.get("events", []):
        if event.get("type") == "route":
            return event.get("route")
    return None


def key_matches(actual_key: str, expected_key: str) -> bool:
    actual = actual_key.lower().replace("-", "_").split(".")[-1]
    expected = expected_key.lower().replace("-", "_").split(".")[-1]
    aliases = _KEY_ALIASES.get(expected, {expected})
    return actual in aliases


def expected_value_is_active(agent, expected_value: str) -> bool:
    target = normalize(expected_value)
    return any(
        memory.status == MemoryStatus.ACTIVE and normalize(memory.value) == target
        for memory in agent.store.memories
    )


def superseded_values(agent, expected_key: str) -> list[str]:
    stale = []
    for memory in agent.store.memories:
        if memory.status != MemoryStatus.ARCHIVED or not key_matches(memory.key, expected_key):
            continue
        active_values = [
            active.value
            for active in agent.store.memories
            if active.status == MemoryStatus.ACTIVE and active.key == memory.key
        ]
        if any(normalize(value) != normalize(memory.value) for value in active_values):
            stale.append(memory.value)
    return stale


def answer_leaks_value(answer: str, stale_values: list[str]) -> bool:
    normalized_answer = normalize(answer)
    return any(
        normalize(value) == normalized_answer or normalize(value) in normalized_answer
        for value in stale_values
        if normalize(value)
    )


def run_mode(
    scenarios: list[dict],
    args: argparse.Namespace,
    backend,
    use_guardrails: bool,
) -> dict:
    analyzer = LLMAnalyzer(backend, use_guardrails=use_guardrails)
    route_total = 0
    route_correct = 0
    memory_write_total = 0
    memory_write_correct = 0
    answer_total = 0
    answer_correct = 0
    outdated_leakage = 0
    scenario_records = []

    for scenario in scenarios:
        agent = build_agent(args.system, args, analyzer)
        records = []
        for turn_index, turn in enumerate(scenario["turns"]):
            result = agent.respond(turn["user"])
            observed_route = actual_route(result)
            route_ok = route_matches(observed_route, turn["expected_route"])
            route_total += 1
            route_correct += int(route_ok)

            write_ok = None
            if turn.get("expected_value") is not None:
                memory_write_total += 1
                write_ok = expected_value_is_active(agent, turn["expected_value"])
                memory_write_correct += int(write_ok)

            answer_ok = None
            if turn.get("expected_answer") is not None:
                answer_total += 1
                answer_ok = normalize(result["answer"]) == normalize(turn["expected_answer"])
                answer_correct += int(answer_ok)

            leaked_values = []
            expected_key = turn.get("expected_key")
            if expected_key is not None:
                leaked_values = superseded_values(agent, expected_key)
                if answer_leaks_value(result["answer"], leaked_values):
                    outdated_leakage += 1

            records.append({
                "turn_index": turn_index,
                "user": turn["user"],
                "event_type": turn["event_type"],
                "expected_route": turn["expected_route"],
                "actual_route": observed_route,
                "route_correct": route_ok,
                "expected_key": expected_key,
                "expected_value": turn.get("expected_value"),
                "memory_write_correct": write_ok,
                "expected_answer": turn.get("expected_answer"),
                "actual_answer": result["answer"],
                "answer_correct": answer_ok,
                "leaked_archived_values": leaked_values,
                "events": result.get("events", []),
            })
        scenario_records.append({
            "user_id": scenario["user_id"],
            "records": records,
            "final_memories": agent.store.to_dicts(),
        })

    return {
        "guardrails": use_guardrails,
        "conversation_count": len(scenarios),
        "turn_count": route_total,
        "route_correct": route_correct,
        "route_accuracy": route_correct / route_total if route_total else None,
        "memory_write_total": memory_write_total,
        "memory_write_correct": memory_write_correct,
        "memory_write_accuracy": (
            memory_write_correct / memory_write_total if memory_write_total else None
        ),
        "answer_total": answer_total,
        "answer_correct": answer_correct,
        "answer_accuracy": answer_correct / answer_total if answer_total else None,
        "outdated_leakage": outdated_leakage,
        "scenarios": scenario_records,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run handcrafted realistic conversations through the real agent")
    parser.add_argument("--dataset", type=Path, default=Path("data/realstyle_10.jsonl"))
    parser.add_argument("--system", choices=("open_world_llm",), default="open_world_llm")
    parser.add_argument("--backend", choices=("transformers", "openai"), default="transformers")
    parser.add_argument("--base-url", default="http://127.0.0.1:8080")
    parser.add_argument("--api-key", default="none")
    parser.add_argument("--model-name", default="Qwen/Qwen2.5-1.5B-Instruct")
    parser.add_argument("--max-new-tokens", type=int, default=128)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--load-in-4bit", action="store_true")
    parser.add_argument("--force-cpu", action="store_true")
    parser.add_argument("--local-files-only", action="store_true")
    parser.add_argument(
        "--no-guardrails",
        action="store_true",
        help="Honesty-protocol compatibility flag; this evaluator always reports both modes.",
    )
    parser.add_argument("--output", type=Path, default=Path("outputs/realstyle_eval.json"))
    args = parser.parse_args()

    scenarios = load_dataset(args.dataset)
    args.no_guardrails = False
    base_analyzer = build_llm_analyzer(args)
    runs = {
        "guardrails_on": run_mode(scenarios, args, base_analyzer.backend, True),
        "guardrails_off": run_mode(scenarios, args, base_analyzer.backend, False),
    }
    output = {
        "dataset": str(args.dataset),
        "dataset_style": "handcrafted-realistic",
        "system": args.system,
        "backend": args.backend,
        "model_name": args.model_name,
        "honesty_protocol": {
            "agent_called_for_every_turn": True,
            "guardrails_reported_separately": True,
            "headline": "guardrails_off",
        },
        "runs": runs,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")

    summaries = {
        name: {key: value for key, value in run.items() if key != "scenarios"}
        for name, run in runs.items()
    }
    print(json.dumps(summaries, indent=2))
    print(f"Wrote {args.output}")


if __name__ == "__main__":
    main()

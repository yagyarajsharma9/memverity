import argparse
import json
from pathlib import Path


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare benchmark summaries")
    parser.add_argument("--output-dir", type=Path, default=Path("outputs"))
    args = parser.parse_args()

    rows = []
    for path in sorted(args.output_dir.glob("*_summary.json")):
        rows.append(json.loads(path.read_text(encoding="utf-8")))

    if not rows:
        raise FileNotFoundError(f"No *_summary.json files found in {args.output_dir}")

    print("system,guardrails,total_questions,correct,accuracy,route_total,route_correct,route_accuracy,memory_write_total,memory_write_correct,memory_write_accuracy,outdated_leakage,avg_active_memory_count,avg_archived_memory_count,patch_count,accepted_patch_count,rejected_patch_count,level_accuracy")
    for row in rows:
        levels = ";".join(
            f"L{level}:{stats['accuracy']:.3f}"
            for level, stats in row.get("by_level", {}).items()
        )
        guardrails = row.get("guardrails", True)
        print(
            f"{row['system']},{guardrails},{row['total_questions']},{row['correct']},"
            f"{row['accuracy']:.4f},{row.get('route_total')},{row.get('route_correct')},"
            f"{row.get('route_accuracy')},{row.get('memory_write_total')},"
            f"{row.get('memory_write_correct')},{row.get('memory_write_accuracy')},"
            f"{row.get('outdated_leakage')},"
            f"{row.get('avg_active_memory_count')},{row.get('avg_archived_memory_count')},"
            f"{row['patch_count']},{row['accepted_patch_count']},{row.get('rejected_patch_count')},{levels}"
        )


if __name__ == "__main__":
    main()

from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]

INCLUDE = (
    "PAPER.md",
    "submission/acl-style/memorypatch_lm.tex",
    "submission/acl-style/references.bib",
    "data/realstyle_10.jsonl",
    "data/stale_axis_probes.jsonl",
    "data/openworld_50_templated.jsonl",
    "data/openworld_50_adversarial.jsonl",
    "data/openworld_200_templated.jsonl",
    "data/openworld_200_adversarial.jsonl",
    "outputs/verification_benchmark.json",
    "outputs/canonicalization_tests.json",
    "outputs/cross_source_benchmark.json",
    "outputs/compaction_demo.json",
    "outputs/realstyle_eval.json",
    "outputs/realstyle_eval_mthos_3b_20260713.json",
    "outputs/stale_headtohead_full.json",
    "figures/fig_task7.svg",
    "figures/fig_task7.pdf",
    "figures/fig_task8.svg",
    "figures/fig_task8.pdf",
)


def selected_files() -> list[Path]:
    files = [ROOT / name for name in INCLUDE]
    files.extend((ROOT / "outputs" / "task7").glob("*_summary.json"))
    files.extend((ROOT / "outputs" / "task8").glob("*_summary.json"))
    return sorted({path.resolve() for path in files if path.is_file()})


TEXT_SUFFIXES = {".bib", ".json", ".jsonl", ".md", ".svg", ".tex"}


def digest(path: Path) -> str:
    """Hash canonical bytes so text artifacts verify across Git checkouts."""
    content = path.read_bytes()
    if path.suffix.lower() in TEXT_SUFFIXES:
        content = content.replace(b"\r\n", b"\n").replace(b"\r", b"\n")
    return hashlib.sha256(content).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate SHA-256 manifest for paper evidence")
    parser.add_argument("--output", type=Path, default=ROOT / "ARTIFACTS.sha256")
    parser.add_argument("--check", action="store_true", help="Verify an existing manifest")
    args = parser.parse_args()

    output = args.output if args.output.is_absolute() else ROOT / args.output
    if args.check:
        failures = []
        for line in output.read_text(encoding="utf-8").splitlines():
            expected, relative = line.split("  ", 1)
            path = ROOT / relative
            if not path.is_file():
                failures.append(f"missing: {relative}")
            elif digest(path) != expected:
                failures.append(f"changed: {relative}")
        if failures:
            print("\n".join(failures), file=sys.stderr)
            raise SystemExit(1)
        print(f"Verified {output}")
        return

    lines = [
        f"{digest(path)}  {path.relative_to(ROOT).as_posix()}"
        for path in selected_files()
    ]
    output.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {output} ({len(lines)} artifacts)")


if __name__ == "__main__":
    main()

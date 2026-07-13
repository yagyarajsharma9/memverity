#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.." || exit 1
PY="C:/Users/yagya/.conda/envs/ad_research/python.exe"
OUT="outputs/task8"
mkdir -p "$OUT"
for variant in templated adversarial; do
  ds="data/${variant}_users.jsonl"
  for sys in vector_memory memorypatch simple_memory; do
    rn="task8_${variant}_${sys}"
    echo "===== $rn ====="
    "$PY" scripts/run_benchmark.py --dataset "$ds" --system "$sys" \
      --output-dir "$OUT" --run-name "$rn" 2>&1 | tail -20
  done
done
echo "TASK8 COMPARE DONE"

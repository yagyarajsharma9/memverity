#!/usr/bin/env bash
set -u
cd "$(dirname "$0")/.." || exit 1
PY="C:/Users/yagya/.conda/envs/ad_research/python.exe"
MODEL="Qwen/Qwen2.5-1.5B-Instruct"
OUT="outputs/task7"
mkdir -p "$OUT"
LOG="$OUT/matrix_remaining.log"
: > "$LOG"

run() {
  local users=$1 variant=$2 guard=$3
  local ds="data/openworld_${users}_${variant}.jsonl"
  local rn="task7_${users}_${variant}_${guard}"
  local gr=""
  [ "$guard" = "noguard" ] && gr="--no-guardrails"
  echo "===== $(date) START $rn =====" | tee -a "$LOG"
  "$PY" scripts/run_benchmark.py --dataset "$ds" --system open_world_llm \
    --model-name "$MODEL" --max-new-tokens 128 --local-files-only \
    --output-dir "$OUT" --run-name "$rn" $gr 2>&1 | tee -a "$LOG"
  echo "===== $(date) END   $rn =====" | tee -a "$LOG"
}

# config 1 (50 templated guard) already running in the smoke; run 2-8
run 50 templated noguard
run 50 adversarial guard
run 50 adversarial noguard
run 200 templated guard
run 200 templated noguard
run 200 adversarial guard
run 200 adversarial noguard
echo "TASK7 REMAINING MATRIX COMPLETE $(date)" | tee -a "$LOG"

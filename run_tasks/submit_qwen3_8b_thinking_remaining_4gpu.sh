#!/bin/bash
# Submit 4 parallel Qwen3-8B-thinking jobs (one GPU + vLLM port each) for incomplete work.
#
# Remaining work (resume/append, no --fresh):
#   remain1  port 8101  typical   task3_oracle          Oracle emotion 47/771
#   remain2  port 8102  atypical  task3,task3_oracle    Aug emotion 209/275 + Oracle 0/275
#   remain3  port 8103  atypical  task4                 Aug appraisal (missing)
#   remain4  port 8104  atypical  task4_oracle          Oracle appraisal (missing)
#
# Usage:
#   bash run_tasks/submit_qwen3_8b_thinking_remaining_4gpu.sh
#   bash run_tasks/submit_qwen3_8b_thinking_remaining_4gpu.sh --dry-run
#
# Optional: pass through extra args to run_all_eval.sh (e.g. never use --fresh here).

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SCRIPT="$ROOT/run_tasks/sbatch_qwen3_8b_thinking_shard.sh"
extra_args=("$@")
dry_run=0
filtered_args=()
for arg in "${extra_args[@]}"; do
  if [[ "$arg" == "--dry-run" ]]; then
    dry_run=1
  else
    filtered_args+=("$arg")
  fi
done

build_sbatch_cmd() {
  local name="$1"
  local port="$2"
  local data_type="$3"
  local tasks="$4"
  SBATCH_CMD=(
    sbatch
    --job-name="qwen3_${name}"
    --export=ALL,SHARD_NAME="$name",DATA_TYPE="$data_type",QWEN_PORT="$port",TASKS="${tasks}"
    "$SCRIPT"
  )
  if (( ${#filtered_args[@]} )); then
    SBATCH_CMD+=("${filtered_args[@]}")
  fi
}

submit_shard() {
  build_sbatch_cmd "$@"
  "${SBATCH_CMD[@]}" | awk '{print $4}'
}

print_shard_plan() {
  local name="$1"
  local port="$2"
  local data_type="$3"
  local tasks="$4"
  local desc="$5"
  build_sbatch_cmd "$name" "$port" "$data_type" "$tasks"
  echo "  ${name}  port=${port}  ${data_type}  tasks=${tasks//;/+}"
  echo "           ${desc}"
  printf "           "; printf '%q ' "${SBATCH_CMD[@]}"; echo
}

echo "Qwen3-8B-thinking: 4-way split for incomplete tasks (append resume)"
echo ""

if (( dry_run )); then
  print_shard_plan remain1 8101 typical "task3_oracle" "~724 scenarios (typical Oracle emotion)"
  print_shard_plan remain2 8102 atypical "task3;task3_oracle" "~66 + 275 scenarios (atypical Aug + Oracle emotion)"
  print_shard_plan remain3 8103 atypical "task4" "1364 MCQA (atypical Aug appraisal)"
  print_shard_plan remain4 8104 atypical "task4_oracle" "1364 MCQA (atypical Oracle appraisal)"
  echo ""
  echo "Dry-run only. Re-run without --dry-run to submit."
  exit 0
fi

J1="$(submit_shard remain1 8101 typical "task3_oracle")"
echo "remain1  job=${J1}  typical   task3_oracle       (~724 scenarios left)"

J2="$(submit_shard remain2 8102 atypical "task3;task3_oracle")"
echo "remain2  job=${J2}  atypical  task3+task3_oracle (~66 + 275 scenarios)"

J3="$(submit_shard remain3 8103 atypical "task4")"
echo "remain3  job=${J3}  atypical  task4              (1364 MCQA)"

J4="$(submit_shard remain4 8104 atypical "task4_oracle")"
echo "remain4  job=${J4}  atypical  task4_oracle       (1364 MCQA)"

echo ""
echo "Submitted. Monitor: squeue -u \$USER -n qwen3_remain1,qwen3_remain2,qwen3_remain3,qwen3_remain4"

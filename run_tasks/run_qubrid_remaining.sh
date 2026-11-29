#!/usr/bin/env bash
# Resume incomplete eval jobs via Qubrid. Append mode; skips finished rows.
#
# Usage:
#   bash run_tasks/run_qubrid_remaining.sh
#   TASKS=task4_oracle bash run_tasks/run_qubrid_remaining.sh   # override task subset
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

LOG_DIR="${LOG_DIR:-run_tasks/logs}"
mkdir -p "$LOG_DIR"
STAMP="$(date +%Y%m%d_%H%M%S)"
MASTER_LOG="$LOG_DIR/qubrid_remaining_${STAMP}.log"

unset EVAL_PROVIDER
export TASK13_WORKERS="${TASK13_WORKERS:-8}"
export TASK2_MAX_JOBS="${TASK2_MAX_JOBS:-8}"
export TASK4_MAX_JOBS="${TASK4_MAX_JOBS:-8}"
export EVAL_API_RETRIES="${EVAL_API_RETRIES:-3}"
export QUBRID_PREFLIGHT="${QUBRID_PREFLIGHT:-1}"
export BAILIAN_PREFLIGHT=0
export DEEPSEEK_PREFLIGHT=0

run_one() {
  local data_type="$1"
  local model="$2"
  local log="$LOG_DIR/qubrid_${data_type}_${model}_${STAMP}.log"
  {
    echo "===== START $data_type / $model $(date -Is) ====="
    echo "provider=qubrid (default) TASK13_WORKERS=$TASK13_WORKERS TASK2_MAX_JOBS=$TASK2_MAX_JOBS TASK4_MAX_JOBS=$TASK4_MAX_JOBS"
    bash run_tasks/run_all_eval.sh --data-type "$data_type" --model "$model"
    echo "===== DONE $data_type / $model $(date -Is) ====="
  } 2>&1 | tee "$log"
}

exec > >(tee -a "$MASTER_LOG") 2>&1
echo "Master log: $MASTER_LOG"
echo "Concurrency: TASK13_WORKERS=$TASK13_WORKERS TASK2_MAX_JOBS=$TASK2_MAX_JOBS TASK4_MAX_JOBS=$TASK4_MAX_JOBS"

for data_type in typical atypical; do
  for model in kimi-k2.5 qwen3-max qwen-plus minimax-m2.5 qwen3.5-plus; do
    run_one "$data_type" "$model"
  done
done

echo "All Qubrid remaining jobs finished $(date -Is)"

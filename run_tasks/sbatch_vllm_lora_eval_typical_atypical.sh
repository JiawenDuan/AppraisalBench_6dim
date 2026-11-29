#!/bin/bash
#SBATCH --job-name=vllm_lora_eval_both
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --output=run_tasks/logs/sbatch_vllm_lora_both_%x_%j.out
#SBATCH --error=run_tasks/logs/sbatch_vllm_lora_both_%x_%j.err
#SBATCH --time=72:00:00

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT"

: "${SHARD_NAME:?Set SHARD_NAME}"
: "${VLLM_PORT:?Set VLLM_PORT}"
: "${TASKS:?Set TASKS (e.g. task1;task2)}"
: "${VLLM_MODEL:?Set VLLM_MODEL to a base model path}"

TASKS="${TASKS//;/,}"

if command -v conda >/dev/null 2>&1; then
  eval "$(conda shell.bash hook)"
  conda activate "${CONDA_ENV_NAME:-appbench}"
elif [[ -z "${CONDA_DEFAULT_ENV:-}" && -z "${VIRTUAL_ENV:-}" ]]; then
  echo "Activate the project environment before running this script." >&2
  exit 1
fi

export QWEN_PORT="$VLLM_PORT"
export QWEN_BASE_URL="http://127.0.0.1:${VLLM_PORT}/v1"
export QWEN_API_KEY="${QWEN_API_KEY:-EMPTY}"
export QWEN_EVAL_MODEL="${VLLM_EVAL_MODEL:-${VLLM_LORA_NAME:-$VLLM_MODEL}}"
export OPENAI_API_KEY="$QWEN_API_KEY"
export VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-16384}"
export EVAL_MCQA_MAX_TOKENS="${EVAL_MCQA_MAX_TOKENS:-4096}"

mkdir -p run_tasks/logs

echo "[$(date -Is)] shard=$SHARD_NAME job=$SLURM_JOB_ID gpu=$CUDA_VISIBLE_DEVICES"
echo "[$(date -Is)] TASKS=$TASKS VLLM_PORT=$VLLM_PORT QWEN_BASE_URL=$QWEN_BASE_URL"
echo "[$(date -Is)] VLLM_MODEL=$VLLM_MODEL VLLM_LORA_PATH=${VLLM_LORA_PATH:-}"

VLLM_PID=""
trap '[[ -n "$VLLM_PID" ]] && kill "$VLLM_PID" 2>/dev/null || true' EXIT

start_vllm_and_wait() {
  local max_attempts="${VLLM_START_ATTEMPTS:-24}"
  local attempt=1
  while (( attempt <= max_attempts )); do
    echo "[$(date -Is)] starting vllm (attempt ${attempt}/${max_attempts})..."
    bash scripts/VLLM_lora_engine.sh &
    VLLM_PID=$!
    local waited=0
    while (( waited < 180 )); do
      if curl -sf "${QWEN_BASE_URL}/models" -H "Authorization: Bearer EMPTY" >/dev/null; then
        echo "[$(date -Is)] vllm ready (pid=$VLLM_PID)"
        return 0
      fi
      if ! kill -0 "$VLLM_PID" 2>/dev/null; then
        echo "[$(date -Is)] vllm exited before ready; retrying..."
        wait "$VLLM_PID" 2>/dev/null || true
        VLLM_PID=""
        break
      fi
      sleep 5
      waited=$((waited + 5))
    done
    if [[ -n "$VLLM_PID" ]]; then
      kill "$VLLM_PID" 2>/dev/null || true
      wait "$VLLM_PID" 2>/dev/null || true
      VLLM_PID=""
    fi
    sleep 30
    attempt=$((attempt + 1))
  done
  echo "[$(date -Is)] failed to start vllm after ${max_attempts} attempts" >&2
  return 1
}

run_eval_split() {
  local data_type="$1"
  local scenarios_file="$2"
  local dialog_file="$3"
  local question_dir="$4"
  local output_root="$5"
  shift 5

  echo "[$(date -Is)] running ${data_type} eval -> ${output_root}"
  SCENARIOS_FILE="$scenarios_file" \
  DIALOG_FILE="$dialog_file" \
  QUESTION_DIR="$question_dir" \
  OUTPUT_ROOT="$output_root" \
  TASKS="$TASKS" \
    bash run_tasks/run_all_eval.sh --data-type "$data_type" --model qwen "$@"
}

start_vllm_and_wait

run_eval_split \
  typical \
  appraisal_recovery_training/data/appraisal_recovery_typical_holdout_eval/scenarios.jsonl \
  appraisal_recovery_training/data/appraisal_recovery_typical_holdout_eval/dialogs.jsonl \
  appraisal_recovery_training/data/appraisal_recovery_typical_holdout_eval/task24_question \
  appraisal_recovery_training/evaluation-format2/typical_holdout \
  "$@"

run_eval_split \
  atypical \
  appraisal_recovery_training/data/appraisal_recovery_holdout_eval/scenarios.jsonl \
  appraisal_recovery_training/data/appraisal_recovery_holdout_eval/dialogs.jsonl \
  appraisal_recovery_training/data/appraisal_recovery_holdout_eval/task24_question \
  appraisal_recovery_training/evaluation-format2/atypical_holdout \
  "$@"

echo "[$(date -Is)] shard=$SHARD_NAME typical+atypical done"

#!/bin/bash
#SBATCH --job-name=qwen3_thk_shard
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --output=run_tasks/logs/sbatch_qwen3_thinking_%x_%j.out
#SBATCH --error=run_tasks/logs/sbatch_qwen3_thinking_%x_%j.err
#SBATCH --time=72:00:00

# One vLLM (Qwen3-8B + thinking) + a subset of eval tasks.
# Set before sbatch (see submit_qwen3_8b_thinking_remaining_4gpu.sh):
#   SHARD_NAME   e.g. remain1
#   DATA_TYPE    atypical | typical
#   QWEN_PORT    e.g. 8101
#   TASKS        e.g. task3;task3_oracle  (semicolon or comma)

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT"

: "${SHARD_NAME:?Set SHARD_NAME (e.g. remain1)}"
: "${DATA_TYPE:?Set DATA_TYPE (atypical or typical)}"
: "${QWEN_PORT:?Set QWEN_PORT (e.g. 8101)}"
: "${TASKS:?Set TASKS (e.g. task3;task3_oracle)}"
TASKS="${TASKS//;/,}"
DATA_TYPE="${DATA_TYPE,,}"

case "$DATA_TYPE" in
  atypical|typical) ;;
  *)
    echo "DATA_TYPE must be atypical or typical, got: $DATA_TYPE" >&2
    exit 1
    ;;
esac

if command -v conda >/dev/null 2>&1; then
  eval "$(conda shell.bash hook)"
  conda activate "${CONDA_ENV_NAME:-appbench}"
elif [[ -z "${CONDA_DEFAULT_ENV:-}" && -z "${VIRTUAL_ENV:-}" ]]; then
  echo "Activate the project environment before running this script." >&2
  exit 1
fi

export QWEN_MODEL="${QWEN_MODEL:-$ROOT/models/Qwen3-8B}"
export QWEN_OUTPUT_LEAF="${QWEN_OUTPUT_LEAF:-Qwen3-8B-thinking}"
export QWEN_BASE_URL="http://127.0.0.1:${QWEN_PORT}/v1"
export QWEN_THINKING="${QWEN_THINKING:-1}"
export EVAL_ENABLE_THINKING="${EVAL_ENABLE_THINKING:-1}"
export VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-16384}"
export EVAL_MCQA_MAX_TOKENS="${EVAL_MCQA_MAX_TOKENS:-4096}"

mkdir -p run_tasks/logs

echo "[$(date -Is)] shard=$SHARD_NAME job=$SLURM_JOB_ID gpu=$CUDA_VISIBLE_DEVICES"
echo "[$(date -Is)] DATA_TYPE=$DATA_TYPE TASKS=$TASKS QWEN_PORT=$QWEN_PORT QWEN_BASE_URL=$QWEN_BASE_URL"

VLLM_PID=""
trap '[[ -n "$VLLM_PID" ]] && kill "$VLLM_PID" 2>/dev/null || true' EXIT

start_vllm_and_wait() {
  local max_attempts="${VLLM_START_ATTEMPTS:-24}"
  local attempt=1
  while (( attempt <= max_attempts )); do
    echo "[$(date -Is)] starting vllm (attempt ${attempt}/${max_attempts})..."
    bash scripts/Qwen3_engine.sh &
    VLLM_PID=$!
    local waited=0
    while (( waited < 180 )); do
      if curl -sf "${QWEN_BASE_URL}/models" -H "Authorization: Bearer EMPTY" >/dev/null; then
        echo "[$(date -Is)] vllm ready (pid=$VLLM_PID)"
        return 0
      fi
      if ! kill -0 "$VLLM_PID" 2>/dev/null; then
        echo "[$(date -Is)] vllm exited before ready (likely GPU OOM); retrying..."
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

start_vllm_and_wait

TASKS="$TASKS" bash run_tasks/run_all_eval.sh --data-type "$DATA_TYPE" --model qwen "$@"

echo "[$(date -Is)] shard=$SHARD_NAME done"

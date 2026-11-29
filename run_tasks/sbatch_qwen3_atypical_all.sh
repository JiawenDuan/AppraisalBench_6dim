#!/bin/bash
#SBATCH --job-name=qwen3_atyp_all
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --output=run_tasks/logs/sbatch_qwen3_atypical_%j.out
#SBATCH --error=run_tasks/logs/sbatch_qwen3_atypical_%j.err
#SBATCH --time=48:00:00

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT"

if command -v conda >/dev/null 2>&1; then
  eval "$(conda shell.bash hook)"
  conda activate "${CONDA_ENV_NAME:-appbench}"
elif [[ -z "${CONDA_DEFAULT_ENV:-}" && -z "${VIRTUAL_ENV:-}" ]]; then
  echo "Activate the project environment before running this script." >&2
  exit 1
fi

export QWEN_MODEL="${QWEN_MODEL:-$ROOT/models/Qwen3-8B}"
export QWEN_BASE_URL="${QWEN_BASE_URL:-http://127.0.0.1:8100/v1}"
export QWEN_PORT="${QWEN_PORT:-8100}"
export VLLM_MAX_MODEL_LEN="${VLLM_MAX_MODEL_LEN:-16384}"
# MCQA default (8192) equals old vLLM max-model-len and triggers 400 Bad Request.
export EVAL_MCQA_MAX_TOKENS="${EVAL_MCQA_MAX_TOKENS:-512}"

mkdir -p run_tasks/logs

echo "[$(date -Is)] job=$SLURM_JOB_ID node=$SLURMD_NODENAME gpu=$CUDA_VISIBLE_DEVICES"
echo "[$(date -Is)] QWEN_MODEL=$QWEN_MODEL QWEN_BASE_URL=$QWEN_BASE_URL VLLM_MAX_MODEL_LEN=$VLLM_MAX_MODEL_LEN EVAL_MCQA_MAX_TOKENS=$EVAL_MCQA_MAX_TOKENS"

bash scripts/Qwen3_engine.sh &
VLLM_PID=$!
trap 'kill "$VLLM_PID" 2>/dev/null || true' EXIT

until curl -sf "${QWEN_BASE_URL}/models" -H "Authorization: Bearer EMPTY" >/dev/null; do
  echo "[$(date -Is)] waiting for vllm..."
  sleep 15
done
echo "[$(date -Is)] vllm ready (pid=$VLLM_PID)"

bash run_tasks/run_all_eval.sh --data-type atypical --model qwen "$@"

echo "[$(date -Is)] all tasks done"

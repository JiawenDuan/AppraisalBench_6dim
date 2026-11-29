#!/usr/bin/env bash
#SBATCH --job-name=art_eval_ckpt
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=56G
#SBATCH --time=72:00:00
#SBATCH --output=appraisal_recovery_training/logs/art_eval_ckpt_%x_%j.out
#SBATCH --error=appraisal_recovery_training/logs/art_eval_ckpt_%x_%j.err

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
cd "$PROJECT_ROOT"

mkdir -p "$PROJECT_ROOT/logs"

: "${BASE_MODEL:?Set BASE_MODEL, e.g. models/Qwen3-8B}"
: "${MODEL_NAME:?Set MODEL_NAME, e.g. art-sft-Qwen3-8B-format3-mixed-ckpt100}"
: "${VLLM_PORT:?Set VLLM_PORT, e.g. 8201}"
LORA_ADAPTER_PATH="${LORA_ADAPTER_PATH:-}"
START_DELAY_SEC="${START_DELAY_SEC:-0}"

if command -v conda >/dev/null 2>&1; then
  eval "$(conda shell.bash hook)"
  conda activate "${CONDA_ENV_NAME:-appbench}"
elif [[ -z "${CONDA_DEFAULT_ENV:-}" && -z "${VIRTUAL_ENV:-}" ]]; then
  echo "Activate the project environment before running this script." >&2
  exit 1
fi

export TASKS="${TASKS:-task1 task2 task3 task4 task3_oracle task4_oracle}"

# Llama must not use Qwen3 reasoning parser (vLLM fails to start otherwise).
# sbatch --export cannot pass empty env vars, so auto-configure here.
if [[ -z "${EVAL_ENABLE_THINKING:-}" ]]; then
  if [[ "$BASE_MODEL" == *[Ll]lama* ]]; then
    EVAL_ENABLE_THINKING=0
  else
    EVAL_ENABLE_THINKING=1
  fi
fi
if [[ "$EVAL_ENABLE_THINKING" == "1" ]] && [[ "$BASE_MODEL" != *[Ll]lama* ]]; then
  export VLLM_REASONING_PARSER="${VLLM_REASONING_PARSER:-qwen3}"
else
  unset VLLM_REASONING_PARSER
fi
export EVAL_ENABLE_THINKING

# Keep only final answer text in outputs (no reasoning trace).
# evaluator/model_utils.py already ignores reasoning_content and strips think tags.
export BASE_MODEL
export LORA_ADAPTER_PATH
export MODEL_NAME
export VLLM_PORT

echo "[$(date -Is)] job=${SLURM_JOB_ID:-local} gpu=${CUDA_VISIBLE_DEVICES:-unset}"
echo "[$(date -Is)] BASE_MODEL=$BASE_MODEL"
if [[ -n "$LORA_ADAPTER_PATH" ]]; then
  echo "[$(date -Is)] LORA_ADAPTER_PATH=$LORA_ADAPTER_PATH"
else
  echo "[$(date -Is)] LORA_ADAPTER_PATH=<none> (backbone mode)"
fi
echo "[$(date -Is)] MODEL_NAME=$MODEL_NAME"
echo "[$(date -Is)] VLLM_PORT=$VLLM_PORT TASKS=$TASKS"
echo "[$(date -Is)] THINKING: VLLM_REASONING_PARSER=${VLLM_REASONING_PARSER:-<disabled>} EVAL_ENABLE_THINKING=$EVAL_ENABLE_THINKING"
if [[ "$START_DELAY_SEC" =~ ^[0-9]+$ ]] && (( START_DELAY_SEC > 0 )); then
  echo "[$(date -Is)] sleeping ${START_DELAY_SEC}s before launch"
  sleep "$START_DELAY_SEC"
fi

bash "$PROJECT_ROOT/run_evaluation.sh"

echo "[$(date -Is)] done MODEL_NAME=$MODEL_NAME"

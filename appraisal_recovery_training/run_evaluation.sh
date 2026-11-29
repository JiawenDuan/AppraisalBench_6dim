#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$REPO_ROOT"

BASE_MODEL="${BASE_MODEL:-$REPO_ROOT/models/Qwen3-8B}"
LORA_ADAPTER_PATH="${LORA_ADAPTER_PATH:-}"
MODEL_NAME="${MODEL_NAME:-qwen-lora}"
VLLM_PORT="${VLLM_PORT:-8200}"
TASKS="${TASKS:-task1 task2}"


export BASE_MODEL
export LORA_ADAPTER_PATH
export MODEL_NAME
export VLLM_PORT
export TASKS

python3 appraisal_recovery_training/run_evaluation.py

#!/bin/bash
#SBATCH --job-name=qwen3_attn
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --output=run_tasks/logs/span_attention_%x_%j.out
#SBATCH --error=run_tasks/logs/span_attention_%x_%j.err
#SBATCH --time=72:00:00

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

CONDITION="${CONDITION:?Set CONDITION=congruent or CONDITION=incongruent}"
MODEL_PATH="${MODEL_PATH:-$ROOT/models/Qwen3-8B}"
OUTPUT_DIR="${OUTPUT_DIR:-output/attention_analysis/qwen3_8b/${CONDITION}}"

# The HF attention script does not start a vLLM HTTP server, but keeping a
# distinct port per Slurm job avoids collisions if torch/distributed or future
# wrappers read MASTER_PORT/PORT from the environment.
ATTENTION_PORT="${ATTENTION_PORT:-8201}"
export MASTER_PORT="${MASTER_PORT:-$ATTENTION_PORT}"
export PORT="${PORT:-$ATTENTION_PORT}"

mkdir -p run_tasks/logs

echo "[$(date -Is)] job=$SLURM_JOB_ID node=$SLURMD_NODENAME gpu=$CUDA_VISIBLE_DEVICES"
echo "[$(date -Is)] CONDITION=$CONDITION MODEL_PATH=$MODEL_PATH OUTPUT_DIR=$OUTPUT_DIR"
echo "[$(date -Is)] ATTENTION_PORT=$ATTENTION_PORT MASTER_PORT=$MASTER_PORT PORT=$PORT"

python attention_analysis/run_span_attention.py \
  --use-existing-input \
  --condition "$CONDITION" \
  --model-path "$MODEL_PATH" \
  --output-dir "$OUTPUT_DIR" \
  --resume \
  --save-token-attention \
  --case-heatmaps \
  "$@"

echo "[$(date -Is)] span attention done: $CONDITION"

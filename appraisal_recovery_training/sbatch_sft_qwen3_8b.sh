#!/usr/bin/env bash
#SBATCH --job-name=art_qwen3_sft
#SBATCH --partition=gpu
#SBATCH --gres=gpu:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=60G
#SBATCH --time=24:00:00
#SBATCH --output=appraisal_recovery_training/logs/art_qwen3_sft_%j.out
#SBATCH --error=appraisal_recovery_training/logs/art_qwen3_sft_%j.err

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
REPO_ROOT="$(cd "$PROJECT_ROOT/.." && pwd)"
cd "$PROJECT_ROOT"

mkdir -p "$PROJECT_ROOT/logs" "$PROJECT_ROOT/checkpoints" "$PROJECT_ROOT/caches"

if command -v conda >/dev/null 2>&1; then
  eval "$(conda shell.bash hook)"
  conda activate "${CONDA_ENV_NAME:-appbench}"
elif [[ -z "${CONDA_DEFAULT_ENV:-}" && -z "${VIRTUAL_ENV:-}" ]]; then
  echo "Activate the project environment before running this script." >&2
  exit 1
fi

export MODEL_ROOT="${MODEL_ROOT:-$REPO_ROOT/models}"
export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"

echo "[$(date -Is)] job=${SLURM_JOB_ID:-local} node=${SLURMD_NODENAME:-local} cuda=${CUDA_VISIBLE_DEVICES:-unset}"
echo "[$(date -Is)] MODEL_ROOT=$MODEL_ROOT"
echo "[$(date -Is)] starting Appraisal Recovery SFT"

bash "$PROJECT_ROOT/sft.sh" "$@"

echo "[$(date -Is)] Appraisal Recovery SFT done"

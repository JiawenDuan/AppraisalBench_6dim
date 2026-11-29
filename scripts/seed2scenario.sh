#!/bin/bash
#SBATCH --job-name=seed2scenario_200
#SBATCH --partition=gpu
#SBATCH --account=你的账号名
#SBATCH --output=output/seed2scenario/slurm_%j.out
#SBATCH --error=output/seed2scenario/slurm_%j.err
#SBATCH --time=08:00:00
#SBATCH --cpus-per-task=2
#SBATCH --mem=8G

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$ROOT"

if command -v conda >/dev/null 2>&1; then
  eval "$(conda shell.bash hook)"
elif [[ -z "${CONDA_DEFAULT_ENV:-}" && -z "${VIRTUAL_ENV:-}" ]]; then
  echo "Activate the project environment before running this script." >&2
  exit 1
fi

conda run -n "${CONDA_ENV_NAME:-appbench}" python seed2scenario/run_seed2scenario.py \
  --limit 200 \
  --output output/seed2scenario/scenarios_200.jsonl
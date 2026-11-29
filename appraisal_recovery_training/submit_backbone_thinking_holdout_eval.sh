#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
ROOT="$(cd "$PROJECT_ROOT/.." && pwd)"
MODEL_ROOT="${MODEL_ROOT:-$ROOT/models}"
SBATCH_SCRIPT="$PROJECT_ROOT/sbatch_run_eval_checkpoint.sh"

dry_run=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry_run=1 ;;
    *)
      echo "Unknown arg: $arg" >&2
      exit 1
      ;;
  esac
done

[[ -f "$SBATCH_SCRIPT" ]] || { echo "Missing sbatch script: $SBATCH_SCRIPT" >&2; exit 1; }

# Thinking backbone eval (no LoRA), all 6 tasks on holdout typical+atypical.
BASE_MODELS=("$MODEL_ROOT/Qwen3-4B" "$MODEL_ROOT/Qwen3-8B")
MODEL_NAMES=("Qwen3-4B-thinking" "Qwen3-8B-thinking")
PORTS=(8401 8421)
DELAYS=(0 30)
TASKS_ALL="task1 task2 task3 task4 task3_oracle task4_oracle"

echo "Submitting thinking-backbone holdout evals (all 6 tasks)"
echo

for i in "${!BASE_MODELS[@]}"; do
  base_model="${BASE_MODELS[$i]}"
  model_name="${MODEL_NAMES[$i]}"
  port="${PORTS[$i]}"
  delay="${DELAYS[$i]}"

  [[ -d "$base_model" ]] || { echo "Missing base model: $base_model" >&2; exit 1; }
  job_name="eval_${model_name//[^a-zA-Z0-9]/_}"

  export_arg="ALL,BASE_MODEL=$base_model,MODEL_NAME=$model_name,VLLM_PORT=$port,START_DELAY_SEC=$delay,TASKS=$TASKS_ALL,VLLM_REASONING_PARSER=qwen3,EVAL_ENABLE_THINKING=1"
  cmd=(sbatch --job-name "$job_name" --export "$export_arg" "$SBATCH_SCRIPT")

  echo "[$((i + 1))/2] $model_name"
  echo "  base_model  : $base_model"
  echo "  vllm_port   : $port"
  echo "  start_delay : ${delay}s"
  echo "  tasks       : $TASKS_ALL"
  printf '  cmd         : '
  printf '%q ' "${cmd[@]}"
  echo

  if (( ! dry_run )); then
    "${cmd[@]}"
  fi
  echo
done

if (( dry_run )); then
  echo "Dry-run only. Re-run without --dry-run to submit."
else
  echo "Submitted backbone thinking jobs."
  echo "Monitor:"
  echo "  squeue -u \$USER | rg Qwen3_4B_thinking\\|Qwen3_8B_thinking"
fi

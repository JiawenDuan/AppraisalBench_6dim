#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
ROOT="$(cd "$PROJECT_ROOT/.." && pwd)"
MODEL_ROOT="${MODEL_ROOT:-$ROOT/models}"
SBATCH_SCRIPT="$PROJECT_ROOT/sbatch_run_eval_checkpoint.sh"

# Four parallel jobs -> four ports with wide gaps.
PORTS=(8481 8501 8521 8541)
TASKS_ALL="task1 task2 task3 task4 task3_oracle task4_oracle"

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

# adapter_path|base_model|model_name
entries=(
  "$PROJECT_ROOT/checkpoints-format4/art-sft-Llama-3.1-8B-Instruct-format4-atypical-only-value0or3-5epoch/checkpoint-170|$MODEL_ROOT/Meta-Llama-3.1-8B-Instruct|art-sft-Llama-3.1-8B-Instruct-format4-atypical-only-value0or3-5epoch"
  "$PROJECT_ROOT/checkpoints-format4/art-sft-Llama-3.1-8B-Instruct-format4-mixed-value0or3-3epoch/checkpoint-339|$MODEL_ROOT/Meta-Llama-3.1-8B-Instruct|art-sft-Llama-3.1-8B-Instruct-format4-mixed-value0or3-3epoch"
  "$PROJECT_ROOT/checkpoints-format5/llama3.1-8b-instruct-trainonly-cot2x-epoch3/checkpoint-54|$MODEL_ROOT/Meta-Llama-3.1-8B-Instruct|llama3.1-8b-instruct-trainonly-cot2x-epoch3"
  "$PROJECT_ROOT/checkpoints-format5/qwen3-8b-trainonly-cot2x-epoch3|$MODEL_ROOT/Qwen3-8B|qwen3-8b-trainonly-cot2x-epoch3"
)

echo "Submitting 4 holdout eval jobs (all 6 tasks, thinking OFF)"
echo

for i in "${!entries[@]}"; do
  IFS='|' read -r adapter_path base_model model_name <<< "${entries[$i]}"
  port="${PORTS[$i]}"
  start_delay_sec="$((i * 20))"

  [[ -d "$adapter_path" ]] || { echo "Missing adapter path: $adapter_path" >&2; exit 1; }
  [[ -d "$base_model" ]] || { echo "Missing base model path: $base_model" >&2; exit 1; }

  job_name="eval_${model_name//[^a-zA-Z0-9]/_}"
  export_arg="ALL,BASE_MODEL=$base_model,LORA_ADAPTER_PATH=$adapter_path,MODEL_NAME=$model_name,VLLM_PORT=$port,START_DELAY_SEC=$start_delay_sec,TASKS=$TASKS_ALL,VLLM_REASONING_PARSER=,EVAL_ENABLE_THINKING=0"
  cmd=(sbatch --job-name "$job_name" --export "$export_arg" "$SBATCH_SCRIPT")

  echo "[$((i + 1))/4] $model_name"
  echo "  base_model   : $base_model"
  echo "  adapter_path : $adapter_path"
  echo "  vllm_port    : $port"
  echo "  start_delay  : ${start_delay_sec}s"
  echo "  tasks        : $TASKS_ALL"
  printf '  cmd          : '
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
  echo "Submitted 4 jobs. Monitor:"
  echo "  squeue -u \$USER"
  echo "  ls -t $PROJECT_ROOT/logs/art_eval_ckpt_eval_* | head"
fi

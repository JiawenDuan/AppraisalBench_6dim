#!/usr/bin/env bash
# Submit non-thinking evals for typical-only and mixed appraisal-recovery checkpoints.
#
# Usage:
#   bash run_tasks/submit_art_typical_strategy_evals.sh --dry-run
#   bash run_tasks/submit_art_typical_strategy_evals.sh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SCRIPT="$ROOT/run_tasks/sbatch_qwen3_8b_thinking_shard.sh"
BASE_MODEL="${MODEL_ROOT:-$ROOT/models}/Qwen3-8B"
TASKS_ALL="task1;task2;task3;task4;task3_oracle;task4_oracle"

dry_run=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry_run=1 ;;
    *)
      echo "Unknown argument: $arg" >&2
      exit 1
      ;;
  esac
done

MODELS=(
  "typical|art-sft-Qwen3-8B-typical-5of8|$ROOT/appraisal_recovery_training/checkpoints/art-sft-Qwen3-8B-typical-5of8"
  "mixed|art-sft-Qwen3-8B-mixed-atypical-typical-5of8|$ROOT/appraisal_recovery_training/checkpoints/art-sft-Qwen3-8B-mixed-atypical-typical-5of8"
)

DATASETS=(
  "atyp_holdout|atypical|8120|SCENARIOS_FILE=appraisal_recovery_training/data/appraisal_recovery_holdout_eval/scenarios.jsonl,DIALOG_FILE=appraisal_recovery_training/data/appraisal_recovery_holdout_eval/dialogs.jsonl,QUESTION_DIR=appraisal_recovery_training/data/appraisal_recovery_holdout_eval/task24_question,OUTPUT_ROOT=appraisal_recovery_training/evaluation/holdout_atypical"
  "typ_holdout|typical|8130|SCENARIOS_FILE=appraisal_recovery_training/data/appraisal_recovery_typical_holdout_eval/scenarios.jsonl,DIALOG_FILE=appraisal_recovery_training/data/appraisal_recovery_typical_holdout_eval/dialogs.jsonl,QUESTION_DIR=appraisal_recovery_training/data/appraisal_recovery_typical_holdout_eval/task24_question,OUTPUT_ROOT=appraisal_recovery_training/evaluation/holdout_typical"
  "typ_full|typical|8140|"
)

build_sbatch_cmd() {
  local job_name="$1"
  local data_type="$2"
  local port="$3"
  local leaf="$4"
  local lora_path="$5"
  local extra_exports="$6"
  local export_arg

  export_arg="ALL,SHARD_NAME=${job_name},DATA_TYPE=${data_type},QWEN_PORT=${port},TASKS=${TASKS_ALL},QWEN_MODEL=${BASE_MODEL},QWEN_LORA_PATH=${lora_path},QWEN_LORA_NAME=${leaf},QWEN_EVAL_MODEL=${leaf},QWEN_OUTPUT_LEAF=${leaf},QWEN_THINKING=0,EVAL_ENABLE_THINKING=0"
  if [[ -n "$extra_exports" ]]; then
    export_arg="${export_arg},${extra_exports}"
  fi
  SBATCH_CMD=(
    sbatch
    --job-name="$job_name"
    --export="$export_arg"
    "$SCRIPT"
    --fresh
  )
}

print_cmd() {
  printf '%q ' "${SBATCH_CMD[@]}"
  echo
}

submit_job() {
  "${SBATCH_CMD[@]}" | awk '{print $4}'
}

echo "Submitting non-thinking evals for typical strategy checkpoints"
echo "  tasks: ${TASKS_ALL//;/,}"
echo "  task2/task4 values: default 0,3"
echo

submitted_names=()
for model_spec in "${MODELS[@]}"; do
  IFS='|' read -r model_tag leaf lora_path <<< "$model_spec"
  [[ -d "$lora_path" ]] || { echo "Missing checkpoint dir: $lora_path" >&2; exit 1; }
  for dataset_spec in "${DATASETS[@]}"; do
    IFS='|' read -r dataset_tag data_type base_port extra_exports <<< "$dataset_spec"
    port="$base_port"
    if [[ "$model_tag" == "mixed" ]]; then
      port=$((base_port + 1))
    fi
    job_name="art_${model_tag}_${dataset_tag}"
    build_sbatch_cmd "$job_name" "$data_type" "$port" "$leaf" "$lora_path" "$extra_exports"
    echo "${job_name}:"
    print_cmd
    if (( ! dry_run )); then
      job_id="$(submit_job)"
      submitted_names+=("$job_name")
      echo "  job=${job_id}"
    fi
    echo
  done
done

if (( dry_run )); then
  echo "Dry-run only. Re-run without --dry-run to submit."
else
  joined="$(IFS=,; echo "${submitted_names[*]}")"
  echo "Submitted. Monitor with:"
  echo "  squeue -u \$USER -n ${joined}"
fi

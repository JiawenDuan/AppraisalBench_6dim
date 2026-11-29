#!/usr/bin/env bash
# Submit appraisal-recovery checkpoint-100 evals on holdout atypical and all typical data.
#
# Usage:
#   bash run_tasks/submit_art_ckpt100_holdout_typical_eval.sh --dry-run
#   bash run_tasks/submit_art_ckpt100_holdout_typical_eval.sh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SCRIPT="$ROOT/run_tasks/sbatch_qwen3_8b_thinking_shard.sh"
CKPT="$ROOT/appraisal_recovery_training/checkpoints/art-sft-Qwen3-8B-task2-5of8/checkpoint-100"
BASE_MODEL="${MODEL_ROOT:-$ROOT/models}/Qwen3-8B"
LORA_NAME="art-sft-qwen3-8b-task2-5of8-ckpt100"
OUTPUT_LEAF="art-sft-Qwen3-8B-task2-5of8-ckpt100"
TASKS_ALL="task1;task2;task3;task4;task3_oracle;task4_oracle"

HOLDOUT_ROOT="appraisal_recovery_training/data/appraisal_recovery_holdout_eval"
HOLDOUT_OUTPUT_ROOT="appraisal_recovery_training/evaluation/holdout_atypical"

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

[[ -d "$CKPT" ]] || { echo "Missing checkpoint: $CKPT" >&2; exit 1; }
[[ -d "$BASE_MODEL" ]] || { echo "Missing base model: $BASE_MODEL" >&2; exit 1; }

python3 appraisal_recovery_training/prepare_holdout_eval.py

build_sbatch_cmd() {
  local name="$1"
  local port="$2"
  local data_type="$3"
  local extra_exports="$4"
  local export_arg

  export_arg="ALL,SHARD_NAME=${name},DATA_TYPE=${data_type},QWEN_PORT=${port},TASKS=${TASKS_ALL},QWEN_MODEL=${BASE_MODEL},QWEN_LORA_PATH=${CKPT},QWEN_LORA_NAME=${LORA_NAME},QWEN_EVAL_MODEL=${LORA_NAME},QWEN_OUTPUT_LEAF=${OUTPUT_LEAF}"
  if [[ -n "$extra_exports" ]]; then
    export_arg="${export_arg},${extra_exports}"
  fi
  SBATCH_CMD=(
    sbatch
    --job-name="$name"
    --export="$export_arg"
    "$SCRIPT"
  )
}

print_cmd() {
  printf '%q ' "${SBATCH_CMD[@]}"
  echo
}

submit_job() {
  "${SBATCH_CMD[@]}" | awk '{print $4}'
}

echo "Submitting ${OUTPUT_LEAF} evals"
echo "  checkpoint: $CKPT"
echo "  base model: $BASE_MODEL"
echo "  tasks: ${TASKS_ALL//;/,}"
echo "  TASK2_VALUES/TASK4_VALUES: 0,3"
echo

holdout_exports="SCENARIOS_FILE=${HOLDOUT_ROOT}/scenarios.jsonl,DIALOG_FILE=${HOLDOUT_ROOT}/dialogs.jsonl,QUESTION_DIR=${HOLDOUT_ROOT}/task24_question,OUTPUT_ROOT=${HOLDOUT_OUTPUT_ROOT}"
build_sbatch_cmd "art_ckpt100_holdout" 8110 "atypical" "$holdout_exports"
echo "Holdout atypical:"
print_cmd
if (( ! dry_run )); then
  holdout_job="$(submit_job)"
  echo "  job=${holdout_job}"
fi

echo
build_sbatch_cmd "art_ckpt100_typical" 8111 "typical" ""
echo "Typical:"
print_cmd
if (( ! dry_run )); then
  typical_job="$(submit_job)"
  echo "  job=${typical_job}"
fi

echo
if (( dry_run )); then
  echo "Dry-run only. Re-run without --dry-run to submit."
else
  echo "Submitted. Monitor with:"
  echo "  squeue -u \$USER -n art_ckpt100_holdout,art_ckpt100_typical"
fi

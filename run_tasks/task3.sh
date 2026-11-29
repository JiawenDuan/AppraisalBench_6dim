#!/usr/bin/env bash
# Task 3: dialog + scenario appraisal_expansion emotion eval (gold from scenarios.jsonl).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1

if [[ -f "$ROOT/run_tasks/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/run_tasks/.env"
  set +a
fi
# shellcheck disable=SC1091
source "$ROOT/run_tasks/provider_common.sh"

if [[ -z "${1:-}" ]]; then
  echo "Missing provider: pass openai or deepseek or qwen as the first argument." >&2
  exit 1
fi
provider="${1}"
provider="${provider,,}"

if configure_eval_provider "$provider" "http://127.0.0.1:8100/v1" "${MODEL_ROOT:-$ROOT/models}/Qwen3-4B"; then
  :
else
  echo "Unknown provider: $provider (use openai|deepseek|qwen|bailian)" >&2
  exit 1
fi

eval_prompt="${EVAL_PROMPT:-task3/eval_emotion_dialog_plus_appraisal}"
dialog_file="${DIALOG_FILE:-output/dialog/gpt4o/dialog.jsonl}"
scenarios_file="${SCENARIOS_FILE:-output/seed2scenario/scenarios.jsonl}"
model_leaf="${eval_model##*/}"
task3_out_dir="${TASK3_OUTPUT_DIR:-output/evaluation/task3}"
output_file="${OUTPUT_FILE:-$task3_out_dir/${model_leaf}.jsonl}"
# When TASK3_APPEND=0: skip first N dialogs (0-based) via Python --offset. Ignored when appending (resume uses sample_id).
TASK3_OFFSET="${TASK3_OFFSET:-0}"
# Set TASK3_APPEND=1 to append to output_file instead of truncating.
TASK3_APPEND="${TASK3_APPEND:-1}"
mkdir -p "$(dirname "$output_file")"

echo "provider=$provider model=$eval_model endpoint=$vllm_endpoint -> $output_file" >&2
[[ "$TASK3_APPEND" != "1" && "$TASK3_OFFSET" != "0" ]] && echo "TASK3_OFFSET=$TASK3_OFFSET (dialogs skipped from start)" >&2
[[ "$TASK3_APPEND" == "1" ]] && echo "TASK3_APPEND=1 (resume by sample_id in output if file exists)" >&2

extra_py=()
if [[ "$TASK3_APPEND" != "1" && "$TASK3_OFFSET" != "0" ]]; then
  extra_py+=(--offset "$TASK3_OFFSET")
fi
if [[ "$TASK3_APPEND" == "1" ]]; then
  extra_py+=(--append)
fi
if [[ -n "${TASK3_ONLY_APPRAISAL_DIM:-}" ]]; then
  extra_py+=(--only_appraisal_dim "$TASK3_ONLY_APPRAISAL_DIM")
  echo "TASK3_ONLY_APPRAISAL_DIM=$TASK3_ONLY_APPRAISAL_DIM (single-dim ablation)" >&2
fi
task3_workers="${TASK3_WORKERS:-1}"
if [[ "$task3_workers" != "1" ]]; then
  echo "TASK3_WORKERS=$task3_workers" >&2
fi
if [[ "${INCLUDE_FLAGGED:-0}" == "1" ]]; then
  extra_py+=(--include_flagged)
  echo "INCLUDE_FLAGGED=1 (evaluating flagged=1 scenarios too)" >&2
fi

python3 evaluator/run_task3_dialog_emotion_eval.py \
  --vllm_endpoint "$vllm_endpoint" \
  --eval_model "$eval_model" \
  --eval_prompt "$eval_prompt" \
  --dialog_file "$dialog_file" \
  --scenarios_file "$scenarios_file" \
  --output_file "$output_file" \
  --workers "$task3_workers" \
  "${extra_py[@]}"

echo "Done: $output_file" >&2

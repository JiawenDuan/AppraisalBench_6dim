#!/usr/bin/env bash
# Task 2: dialog-only 4-option appraisal MCQA (one JSONL per dimension under task2_question).
#
# OpenAI-compatible relay (same client as official OpenAI; put real key in run_tasks/.env):
#   OPENAI_BASE_URL=http://35.164.11.19:3887/v1
#   OPENAI_API_KEY=sk-xxxx
#   OPENAI_MODEL=gpt-4o
# Or: bash run_tasks/task2.sh openai   (script defaults base URL to the relay above if unset)
# Parallel: TASK2_PARALLEL=1 — openai/deepseek run up to 6 dimension jsonls per batch (TASK2_MAX_JOBS default 32);
# qwen: defaults to TASK2_PARALLEL=1 with TASK2_MAX_JOBS=3. Override: TASK2_PARALLEL=0 or TASK2_MAX_JOBS=4.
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
  echo "Missing provider: pass openai, deepseek, or qwen as the first argument, e.g.: bash $0 openai" >&2
  exit 1
fi
provider="${1,,}"

if configure_eval_provider "$provider" "http://127.0.0.1:8200/v1" "${MODEL_ROOT:-$ROOT/models}/Qwen3-4B"; then
  :
else
  echo "Unknown provider: $provider (use: bash $0 openai|deepseek|qwen|bailian)" >&2
  exit 1
fi

# Local Qwen: default parallel dimension batches (3 at a time unless TASK2_MAX_JOBS is set). Override: TASK2_PARALLEL=0.
if [[ "$provider" == "qwen" ]] && [[ -z "${TASK2_PARALLEL+x}" ]]; then
  export TASK2_PARALLEL=1
fi

eval_prompt="${EVAL_PROMPT:-task2/given_dialog_infer_appraisal}"
question_dir="${QUESTION_DIR:-output/evaluation/task2_question}"
dialog_file="${DIALOG_FILE:-}"
scenarios_file="${SCENARIOS_FILE:-output/seed2scenario/scenarios.jsonl}"
model_leaf="${eval_model##*/}"
output_dir="${OUTPUT_DIR:-output/evaluation/task2/${model_leaf}}"
TASK2_OFFSET="${TASK2_OFFSET:-0}"
TASK2_APPEND="${TASK2_APPEND:-1}"
mkdir -p "$output_dir"

shopt -s nullglob
jsonl_paths=("$ROOT/$question_dir"/*.jsonl)
if [[ ${#jsonl_paths[@]} -eq 0 ]]; then
  echo "No *.jsonl under $ROOT/$question_dir" >&2
  exit 1
fi

echo "provider=$provider model=$eval_model endpoint=$vllm_endpoint" >&2
echo "questions=$question_dir -> $output_dir" >&2
[[ -n "$dialog_file" ]] && echo "dialog_file=$dialog_file (override question dialog per scenario_id)" >&2
tp2="${TASK2_PARALLEL:-0}"
tp2_lc="${tp2,,}"
use_parallel2=0
if [[ "$tp2_lc" == "1" || "$tp2_lc" == "yes" || "$tp2_lc" == "true" ]]; then
  use_parallel2=1
fi
task2_max_jobs=1
if [[ "$use_parallel2" -eq 1 ]]; then
  if [[ -n "${TASK2_MAX_JOBS:-}" ]]; then
    task2_max_jobs="$TASK2_MAX_JOBS"
  elif [[ "$provider" == "qwen" ]]; then
    task2_max_jobs=3
  else
    task2_max_jobs=32
  fi
  [[ "$task2_max_jobs" =~ ^[0-9]+$ ]] || {
    echo "TASK2_MAX_JOBS must be a non-negative integer, got: ${TASK2_MAX_JOBS:-<empty>}" >&2
    exit 1
  }
  ((task2_max_jobs >= 1)) || {
    echo "TASK2_MAX_JOBS must be >= 1" >&2
    exit 1
  }
  echo "TASK2_PARALLEL=1 (batch up to $task2_max_jobs dimension jsonls at a time)" >&2
fi
[[ "$TASK2_OFFSET" != "0" ]] && echo "TASK2_OFFSET=$TASK2_OFFSET (resume per dimension file)" >&2
[[ "$TASK2_APPEND" == "1" ]] && echo "TASK2_APPEND=1 (appending)" >&2

extra_py=()
if [[ "$TASK2_APPEND" != "1" && "$TASK2_OFFSET" != "0" ]]; then
  extra_py+=(--offset "$TASK2_OFFSET")
fi
if [[ "$TASK2_APPEND" == "1" ]]; then
  extra_py+=(--append)
fi
TASK2_VALUES="${TASK2_VALUES-0,3}"
if [[ -n "$TASK2_VALUES" ]]; then
  extra_py+=(--values "$TASK2_VALUES")
  echo "TASK2_VALUES=$TASK2_VALUES (only rows with matching correct_value)" >&2
else
  echo "TASK2_VALUES is empty (evaluating all correct_value rows)" >&2
fi
if [[ -n "$dialog_file" ]]; then
  extra_py+=(--dialog_file "$dialog_file")
fi
extra_py+=(--scenarios_file "$scenarios_file")
if [[ "${INCLUDE_FLAGGED:-0}" == "1" ]]; then
  extra_py+=(--include_flagged)
  echo "INCLUDE_FLAGGED=1 (evaluating flagged=1 scenarios too)" >&2
fi
if [[ "${TASK2_SKIP_FAILED_AFTER_RETRY:-1}" == "1" ]]; then
  extra_py+=(--skip_failed_after_retry)
  echo "TASK2_SKIP_FAILED_AFTER_RETRY=1 (write failed rows and continue)" >&2
fi

run_task2_one_jsonl() {
  local abs="$1"
  local base stem rel out_file run_py current_lines resume_offset

  base="$(basename "$abs")"
  stem="${base%.jsonl}"
  rel="${abs#$ROOT/}"
  out_file="${output_dir}/${stem}.jsonl"
  echo "  $rel -> $out_file" >&2
  run_py=("${extra_py[@]}")
  if [[ "$TASK2_APPEND" == "1" ]]; then
    echo "    resume by scenario_id in existing output (${stem}.jsonl)" >&2
  fi
  eval_api_retries="${EVAL_API_RETRIES:-2}"
  python3 evaluator/run_task2_appraisal_mcqa_eval.py \
    --vllm_endpoint "$vllm_endpoint" \
    --eval_model "$eval_model" \
    --eval_prompt "$eval_prompt" \
    --question_file "$rel" \
    --output_file "${out_file#$ROOT/}" \
    --api_retries "$eval_api_retries" \
    "${run_py[@]}"
}

task2_wait_fail=0
batch_i=0
task2_batch_pids=()
for abs in "${jsonl_paths[@]}"; do
  base="$(basename "$abs")"
  if [[ "$base" == debug_* ]]; then
    continue
  fi
  if [[ "$use_parallel2" -eq 1 ]]; then
    run_task2_one_jsonl "$abs" &
    task2_batch_pids+=("$!")
    ((++batch_i))
    if (( batch_i % task2_max_jobs == 0 )); then
      for pid in "${task2_batch_pids[@]}"; do
        wait "$pid" || task2_wait_fail=1
      done
      task2_batch_pids=()
    fi
  else
    if ! run_task2_one_jsonl "$abs"; then
      echo "Stopping after failure." >&2
      exit 1
    fi
  fi
done
if [[ "$use_parallel2" -eq 1 ]] && (( ${#task2_batch_pids[@]} > 0 )); then
  for pid in "${task2_batch_pids[@]}"; do
    wait "$pid" || task2_wait_fail=1
  done
fi
[[ "$task2_wait_fail" -eq 0 ]] || {
  echo "One or more task2 dimension subprocesses failed (non-zero exit)." >&2
  exit 1
}

echo "Done under $output_dir" >&2

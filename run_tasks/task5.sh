#!/usr/bin/env bash
# Task 5: seed event + appraisal-dimension wording + N-way MCQA (N = appraisal dims in DIM_ORDER).
# Keeps evaluator/task5_mcqa_records.py + seed2scenario/appraisal_dimensions_static.py in sync
# (6 keys: … responsibility_control circumstance).
# By default reads scenarios.jsonl and builds each question on the fly (no task5_question JSONL required).
# Optional: export questions with python3 evaluator/run_task5_build_7way_mcq.py, then set
#   TASK5_USE_QUESTION_JSONL=1 and QUESTION_DIR=output/evaluation/task5_question to evaluate from files.
#
# OpenAI-compatible relay (see run_tasks/.env):
#   OPENAI_BASE_URL=http://35.164.11.19:3887/v1
#   OPENAI_API_KEY=sk-xxxx
#   OPENAI_MODEL=gpt-4o
#
# Parallel: TASK5_PARALLEL=1 runs appraisal dimensions in batches (TASK5_MAX_JOBS default 32 for openai/deepseek).
# qwen defaults to TASK5_PARALLEL=1 with TASK5_MAX_JOBS=3. Override: TASK5_PARALLEL=0.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1

if [[ -f "$ROOT/run_tasks/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/run_tasks/.env"
  set +a
fi

if [[ -z "${1:-}" ]]; then
  echo "Missing provider: pass openai, deepseek, or qwen as the first argument, e.g.: bash $0 openai" >&2
  exit 1
fi
provider="${1,,}"

if [[ "$provider" == "deepseek" ]]; then
  vllm_endpoint="${DEEPSEEK_BASE_URL:-https://api.deepseek.com/v1}"
  eval_model="${DEEPSEEK_MODEL:-deepseek-chat}"
  export OPENAI_API_KEY="${DEEPSEEK_API_KEY:-}"
  if [[ -z "$OPENAI_API_KEY" ]]; then
    echo "Set DEEPSEEK_API_KEY in run_tasks/.env (or export it) for provider=deepseek" >&2
    exit 1
  fi
elif [[ "$provider" == "openai" ]]; then
  vllm_endpoint="${OPENAI_BASE_URL:-http://35.164.11.19:3887/v1}"
  eval_model="${OPENAI_MODEL:-gpt-4o}"
  if [[ -z "${OPENAI_API_KEY:-}" ]]; then
    echo "Set OPENAI_API_KEY in run_tasks/.env for provider=openai" >&2
    exit 1
  fi
elif [[ "$provider" == "qwen" ]]; then
  # Local vLLM (OpenAI-compatible) for Qwen models.
  export QWEN_BASE_URL="${QWEN_BASE_URL:-http://127.0.0.1:8100/v1}"
  export QWEN_API_KEY="${QWEN_API_KEY:-EMPTY}"
  # IMPORTANT: must match the `/v1/models` returned id for the served model.
  export QWEN_MODEL="${QWEN_MODEL:-${MODEL_ROOT:-$ROOT/models}/Qwen3-4B}"
  vllm_endpoint="$QWEN_BASE_URL"
  eval_model="$QWEN_MODEL"
  export OPENAI_API_KEY="$QWEN_API_KEY"
else
  echo "Unknown provider: $provider (use: bash $0 openai|deepseek|qwen)" >&2
  exit 1
fi

# Local Qwen: default parallel appraisal-dimension jobs. Override: TASK5_PARALLEL=0.
if [[ "$provider" == "qwen" ]] && [[ -z "${TASK5_PARALLEL+x}" ]]; then
  export TASK5_PARALLEL=1
fi

eval_prompt="${EVAL_PROMPT:-task5/given_seed_definition_match_appraisal_expansion}"
scenarios_file="${SCENARIOS_FILE:-output/seed2scenario/scenarios.jsonl}"
shuffle_seed="${TASK5_SHUFFLE_SEED:-42}"
model_leaf="${eval_model##*/}"
output_dir="${OUTPUT_DIR:-output/evaluation/task5/${model_leaf}}"
TASK5_OFFSET="${TASK5_OFFSET:-0}"
TASK5_APPEND="${TASK5_APPEND:-1}"
mkdir -p "$output_dir"

extra_eval_args=(--api_retries "${EVAL_API_RETRIES:-2}")
if [[ "${INCLUDE_FLAGGED:-0}" == "1" ]]; then
  extra_eval_args+=(--include_flagged)
  echo "INCLUDE_FLAGGED=1 (evaluating flagged=1 scenarios too)" >&2
fi
if [[ -n "${LIMIT:-}" ]]; then
  extra_eval_args+=(--limit "${LIMIT}")
fi
if [[ "$TASK5_APPEND" != "1" && "$TASK5_OFFSET" != "0" ]]; then
  extra_eval_args+=(--offset "$TASK5_OFFSET")
fi
if [[ "$TASK5_APPEND" == "1" ]]; then
  extra_eval_args+=(--append)
fi

echo "provider=$provider model=$eval_model endpoint=$vllm_endpoint" >&2
[[ "$TASK5_OFFSET" != "0" ]] && echo "TASK5_OFFSET=$TASK5_OFFSET (resume per dimension file)" >&2
[[ "$TASK5_APPEND" == "1" ]] && echo "TASK5_APPEND=1 (appending)" >&2

tp5_lc="${TASK5_PARALLEL:-0}"
tp5_lc="${tp5_lc,,}"
use_parallel5=0
if [[ "$tp5_lc" == "1" || "$tp5_lc" == "yes" || "$tp5_lc" == "true" ]]; then
  use_parallel5=1
fi
task5_max_jobs=1
if [[ "$use_parallel5" -eq 1 ]]; then
  if [[ -n "${TASK5_MAX_JOBS:-}" ]]; then
    task5_max_jobs="$TASK5_MAX_JOBS"
  elif [[ "$provider" == "qwen" ]]; then
    task5_max_jobs=3
  else
    task5_max_jobs=32
  fi
  [[ "$task5_max_jobs" =~ ^[0-9]+$ ]] || {
    echo "TASK5_MAX_JOBS must be a non-negative integer, got: ${TASK5_MAX_JOBS:-<empty>}" >&2
    exit 1
  }
  ((task5_max_jobs >= 1)) || {
    echo "TASK5_MAX_JOBS must be >= 1" >&2
    exit 1
  }
  echo "TASK5_PARALLEL=1 (batch up to $task5_max_jobs dimension jobs at a time)" >&2
fi

run_task5_from_jsonl() {
  local abs="$1"
  local base stem rel out_file
  local -a run_eval_args
  base="$(basename "$abs")"
  stem="${base%.jsonl}"
  rel="${abs#$ROOT/}"
  out_file="${output_dir}/${stem}.jsonl"
  echo "  $rel -> $out_file" >&2
  run_eval_args=("${extra_eval_args[@]}")
  if [[ "$TASK5_APPEND" == "1" ]]; then
    local current_lines=0
    local resume_offset
    if [[ -f "$out_file" ]]; then
      current_lines=$(wc -l < "$out_file")
    fi
    resume_offset="$current_lines"
    if [[ "$TASK5_OFFSET" =~ ^[0-9]+$ ]] && (( TASK5_OFFSET > current_lines )); then
      resume_offset="$TASK5_OFFSET"
    fi
    run_eval_args+=(--offset "$resume_offset")
    echo "    resume_offset=$resume_offset (auto from existing output lines)" >&2
  fi
  python3 evaluator/run_task5_appraisal_dimension_mcqa_eval.py \
    --vllm_endpoint "$vllm_endpoint" \
    --eval_model "$eval_model" \
    --eval_prompt "$eval_prompt" \
    --question_file "$rel" \
    --scenarios_file "$scenarios_file" \
    --output_file "${out_file#$ROOT/}" \
    "${run_eval_args[@]}"
}

run_task5_one_dim() {
  local dim="$1"
  local out_file="${output_dir}/${dim}.jsonl"
  echo "  $scenarios_file dim=$dim -> $out_file" >&2
  local -a run_eval_args
  run_eval_args=("${extra_eval_args[@]}")
  if [[ "$TASK5_APPEND" == "1" ]]; then
    local current_lines=0
    local resume_offset
    if [[ -f "$out_file" ]]; then
      current_lines=$(wc -l < "$out_file")
    fi
    resume_offset="$current_lines"
    if [[ "$TASK5_OFFSET" =~ ^[0-9]+$ ]] && (( TASK5_OFFSET > current_lines )); then
      resume_offset="$TASK5_OFFSET"
    fi
    run_eval_args+=(--offset "$resume_offset")
    echo "    resume_offset=$resume_offset (auto from existing output lines)" >&2
  fi
  python3 evaluator/run_task5_appraisal_dimension_mcqa_eval.py \
    --vllm_endpoint "$vllm_endpoint" \
    --eval_model "$eval_model" \
    --eval_prompt "$eval_prompt" \
    --scenarios_file "$scenarios_file" \
    --appraisal_dimension "$dim" \
    --shuffle_seed "$shuffle_seed" \
    --output_file "${out_file#$ROOT/}" \
    "${run_eval_args[@]}"
}

if [[ "${TASK5_USE_QUESTION_JSONL:-0}" == "1" ]]; then
  question_dir="${QUESTION_DIR:-output/evaluation/task5_question}"
  shopt -s nullglob
  jsonl_paths=("$ROOT/$question_dir"/*.jsonl)
  if [[ ${#jsonl_paths[@]} -eq 0 ]]; then
    echo "TASK5_USE_QUESTION_JSONL=1 but no *.jsonl under $ROOT/$question_dir" >&2
    echo "Run: python3 evaluator/run_task5_build_7way_mcq.py" >&2
    exit 1
  fi
  echo "mode=prebuilt_jsonl questions=$question_dir -> $output_dir" >&2
  task5_wait_fail=0
  batch_i=0
  task5_batch_pids=()
  for abs in "${jsonl_paths[@]}"; do
    base="$(basename "$abs")"
    if [[ "$base" == debug_* ]]; then
      continue
    fi
    if [[ "$use_parallel5" -eq 1 ]]; then
      run_task5_from_jsonl "$abs" &
      task5_batch_pids+=("$!")
      ((++batch_i))
      if (( batch_i % task5_max_jobs == 0 )); then
        for pid in "${task5_batch_pids[@]}"; do
          wait "$pid" || task5_wait_fail=1
        done
        task5_batch_pids=()
      fi
    else
      if ! run_task5_from_jsonl "$abs"; then
        echo "Stopping after failure." >&2
        exit 1
      fi
    fi
  done
  if [[ "$use_parallel5" -eq 1 ]] && (( ${#task5_batch_pids[@]} > 0 )); then
    for pid in "${task5_batch_pids[@]}"; do
      wait "$pid" || task5_wait_fail=1
    done
  fi
  [[ "$task5_wait_fail" -eq 0 ]] || {
    echo "One or more task5 dimension subprocesses failed (non-zero exit)." >&2
    exit 1
  }
else
  if [[ ! -f "$ROOT/$scenarios_file" ]]; then
    echo "Missing scenarios file: $ROOT/$scenarios_file" >&2
    exit 1
  fi
  echo "mode=on_the_fly scenarios=$scenarios_file seed=$shuffle_seed -> $output_dir" >&2
  # Must match seed2scenario/appraisal_dimensions_static.py DIM_ORDER (6 appraisals.jsonl keys).
  task5_wait_fail=0
  batch_i=0
  task5_batch_pids=()
  for dim in attention certainty effort pleasantness responsibility_control circumstance; do
    if [[ "$use_parallel5" -eq 1 ]]; then
      run_task5_one_dim "$dim" &
      task5_batch_pids+=("$!")
      ((++batch_i))
      if (( batch_i % task5_max_jobs == 0 )); then
        for pid in "${task5_batch_pids[@]}"; do
          wait "$pid" || task5_wait_fail=1
        done
        task5_batch_pids=()
      fi
    else
      if ! run_task5_one_dim "$dim"; then
        echo "Stopping after failure." >&2
        exit 1
      fi
    fi
  done
  if [[ "$use_parallel5" -eq 1 ]] && (( ${#task5_batch_pids[@]} > 0 )); then
    for pid in "${task5_batch_pids[@]}"; do
      wait "$pid" || task5_wait_fail=1
    done
  fi
  [[ "$task5_wait_fail" -eq 0 ]] || {
    echo "One or more task5 dimension subprocesses failed (non-zero exit)." >&2
    exit 1
  }
fi

echo "Done under $output_dir" >&2

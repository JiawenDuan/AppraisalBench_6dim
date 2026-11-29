#!/usr/bin/env bash
# Build Task 2 / Task 4 shared MCQA JSONL (one file per appraisal dimension).
#
# Default: 6 dimensions in parallel (--dimensions one-at-a-time).
# Sequential: TASK2_QUESTION_SEQUENTIAL=1
#
# Resume (续跑): TASK2_QUESTION_APPEND=1
#   - Does not unlink existing *.jsonl; appends new lines.
#   - Offset: if TASK2_QUESTION_OFFSET is a non‑negative integer, use it for all dims;
#     else when appending, use wc -l of that dimension's file (per-job, so dims can diverge safely).
#
# Overrides: TASK2_QUESTION_OUT_DIR (default output/evaluation/task2_question).
set -euo pipefail

cd /home/jiawen/AppraisalBench_6dim

set -a
source run_tasks/.env
set +a

# Must match DIMENSIONS in evaluator/run_task2_build_binary_qa.py.
DIMS=(attention certainty effort pleasantness responsibility_control circumstance)

TASK2_QUESTION_OUT_DIR="${TASK2_QUESTION_OUT_DIR:-output/evaluation/task2_question}"

offset_for_dim() {
  local dim="$1"
  if [[ "${TASK2_QUESTION_OFFSET:-}" =~ ^[0-9]+$ ]]; then
    echo "${TASK2_QUESTION_OFFSET}"
    return 0
  fi
  if [[ "${TASK2_QUESTION_APPEND:-0}" != "1" ]]; then
    echo 0
    return 0
  fi
  local f="${TASK2_QUESTION_OUT_DIR}/${dim}.jsonl"
  if [[ -f "$f" ]]; then
    wc -l <"$f" | tr -d ' \t'
  else
    echo 0
  fi
}

run_one_dim() {
  local dim="$1"
  local offs
  offs="$(offset_for_dim "$dim")"

  if [[ "${TASK2_QUESTION_APPEND:-0}" == "1" ]]; then
    echo "[task2_question] dim=$dim APPEND resume offset=$offs" >&2
    PYTHONPATH=. python3 evaluator/run_task2_build_binary_qa.py \
      --scenarios output/seed2scenario/scenarios.jsonl \
      --dialogs output/dialog/gpt4o/dialog.jsonl \
      --output-dir "${TASK2_QUESTION_OUT_DIR}" \
      --dimensions "$dim" \
      --offset "$offs" \
      --append
  else
    echo "[task2_question] starting dim=$dim (full rewrite, offset=$offs)" >&2
    PYTHONPATH=. python3 evaluator/run_task2_build_binary_qa.py \
      --scenarios output/seed2scenario/scenarios.jsonl \
      --dialogs output/dialog/gpt4o/dialog.jsonl \
      --output-dir "${TASK2_QUESTION_OUT_DIR}" \
      --dimensions "$dim" \
      --offset "$offs"
  fi
  echo "[task2_question] done dim=$dim" >&2
}

if [[ "${TASK2_QUESTION_APPEND:-0}" == "1" ]] && [[ ! "${TASK2_QUESTION_OFFSET:-}" =~ ^[0-9]+$ ]]; then
  echo "[task2_question] TASK2_QUESTION_APPEND=1; per-dimension offset = lines in *.jsonl (or set TASK2_QUESTION_OFFSET)." >&2
fi

if [[ "${TASK2_QUESTION_SEQUENTIAL:-0}" == "1" ]]; then
  for dim in "${DIMS[@]}"; do
    run_one_dim "$dim"
  done
  echo "Done (sequential)." >&2
  exit 0
fi

pids=()
for dim in "${DIMS[@]}"; do
  run_one_dim "$dim" &
  pids+=("$!")
done
status=0
for pid in "${pids[@]}"; do
  wait "$pid" || status=1
done

if [[ "$status" -ne 0 ]]; then
  echo "One or more dimension jobs failed (exit $status)." >&2
  exit "$status"
fi
echo "Done (parallel, ${#DIMS[@]} dims)." >&2

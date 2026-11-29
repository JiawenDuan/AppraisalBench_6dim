#!/usr/bin/env bash
# core9_400 first-50 (manifest order, scenario_id-aligned): Task1–5 + Task3/4 oracle.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

EXPERIMENT=atypical_appraisal_experiment
BASE="${EXPERIMENT}/output/core9_400_regen"
SUBSET="${BASE}/subset50"
EVAL="${SUBSET}/eval"
N="${SUBSET_N:-50}"

if [[ -f "$ROOT/run_tasks/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/run_tasks/.env"
  set +a
fi

# One retry after API failure (2 attempts total). Task3 content-filter uses the same policy.
export EVAL_API_RETRIES="${EVAL_API_RETRIES:-2}"

echo "==> Build subset50 (aligned by scenario_id / sample_manifest order)"
conda run -n appbench --no-capture-output python "${EXPERIMENT}/filter_subset_by_sample_ids.py" \
  --manifest "${BASE}/sample_manifest.jsonl" \
  --scenarios "${BASE}/combined_scenarios.jsonl" \
  --dialogs "${BASE}/dialogs.jsonl" \
  --questions-dir "${BASE}/task24_questions" \
  --output-dir "$SUBSET" \
  --n "$N" \
  --require-all-dims

SCENARIOS="${SUBSET}/scenarios.jsonl"
DIALOG="${SUBSET}/dialogs.jsonl"
QUESTIONS="${SUBSET}/task24_questions"

mkdir -p "${EVAL}/task1" "${EVAL}/task2/gpt-4o" "${EVAL}/task3" "${EVAL}/task3_oracle" \
  "${EVAL}/task4/gpt-4o" "${EVAL}/task4_oracle/gpt-4o" "${EVAL}/task5/gpt-4o"

echo "==> Task1"
DIALOG_FILE="$DIALOG" \
SCENARIOS_FILE="$SCENARIOS" \
OUTPUT_FILE="${EVAL}/task1/gpt-4o.jsonl" \
TASK1_APPEND=0 \
conda run -n appbench --no-capture-output bash run_tasks/task1.sh openai

echo "==> Task2"
QUESTION_DIR="$QUESTIONS" \
OUTPUT_DIR="${EVAL}/task2/gpt-4o" \
TASK2_APPEND=0 \
TASK2_PARALLEL=1 \
TASK2_MAX_JOBS=6 \
conda run -n appbench --no-capture-output bash run_tasks/task2.sh openai

echo "==> Task3"
DIALOG_FILE="$DIALOG" \
SCENARIOS_FILE="$SCENARIOS" \
OUTPUT_FILE="${EVAL}/task3/gpt-4o.jsonl" \
TASK3_OUTPUT_DIR="${EVAL}/task3" \
TASK3_APPEND=0 \
conda run -n appbench --no-capture-output bash run_tasks/task3.sh openai

echo "==> Task3 oracle"
DIALOG_FILE="$DIALOG" \
SCENARIOS_FILE="$SCENARIOS" \
OUTPUT_FILE="${EVAL}/task3_oracle/gpt-4o.jsonl" \
TASK3_OUTPUT_DIR="${EVAL}/task3_oracle" \
TASK3_APPEND=0 \
conda run -n appbench --no-capture-output bash run_tasks/task3_oracle.sh openai

echo "==> Task4"
QUESTION_DIR="$QUESTIONS" \
OUTPUT_DIR="${EVAL}/task4/gpt-4o" \
TASK4_EVAL_SUBDIR="task4" \
TASK4_APPEND=0 \
TASK4_PARALLEL=1 \
TASK4_MAX_JOBS=6 \
conda run -n appbench --no-capture-output bash run_tasks/task4.sh openai

echo "==> Task4 oracle"
QUESTION_DIR="$QUESTIONS" \
OUTPUT_DIR="${EVAL}/task4_oracle/gpt-4o" \
TASK4_EVAL_SUBDIR="task4_oracle" \
TASK4_APPEND=0 \
TASK4_PARALLEL=1 \
TASK4_MAX_JOBS=6 \
conda run -n appbench --no-capture-output bash run_tasks/task4_oracle.sh openai

echo "==> Task5"
SCENARIOS_FILE="$SCENARIOS" \
OUTPUT_DIR="${EVAL}/task5/gpt-4o" \
TASK5_APPEND=0 \
TASK5_PARALLEL=1 \
TASK5_MAX_JOBS=6 \
conda run -n appbench --no-capture-output bash run_tasks/task5.sh openai

echo "Done (subset50, n=$N, aligned sample_ids in ${SUBSET}/sample_ids.json)"
echo "  task1:        ${EVAL}/task1/gpt-4o.jsonl"
echo "  task2:        ${EVAL}/task2/gpt-4o/"
echo "  task3:        ${EVAL}/task3/gpt-4o.jsonl"
echo "  task3_oracle: ${EVAL}/task3_oracle/gpt-4o.jsonl"
echo "  task4:        ${EVAL}/task4/gpt-4o/"
echo "  task4_oracle: ${EVAL}/task4_oracle/gpt-4o/"
echo "  task5:        ${EVAL}/task5/gpt-4o/"

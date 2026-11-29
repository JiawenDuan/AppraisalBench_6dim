#!/usr/bin/env bash
# subset50: Task3/4 + oracle with deepseek-chat
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SUBSET=atypical_appraisal_experiment/output/core9_400_regen/subset50
EVAL="${SUBSET}/eval"

if [[ -f "$ROOT/run_tasks/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/run_tasks/.env"
  set +a
fi

export EVAL_API_RETRIES="${EVAL_API_RETRIES:-2}"
export DIALOG_FILE="${SUBSET}/dialogs.jsonl"
export SCENARIOS_FILE="${SUBSET}/scenarios.jsonl"
export QUESTION_DIR="${SUBSET}/task24_questions"

mkdir -p "${EVAL}/task3" "${EVAL}/task3_oracle" "${EVAL}/task4/deepseek-chat" "${EVAL}/task4_oracle/deepseek-chat"

echo "==> Task3 oracle (deepseek)"
export OUTPUT_FILE="${EVAL}/task3_oracle/deepseek-chat.jsonl"
export TASK3_OUTPUT_DIR="${EVAL}/task3_oracle"
export TASK3_APPEND=0
conda run -n appbench --no-capture-output bash run_tasks/task3_oracle.sh deepseek

echo "==> Task4 (deepseek)"
export OUTPUT_DIR="${EVAL}/task4/deepseek-chat"
export TASK4_EVAL_SUBDIR="task4"
export TASK4_APPEND=0
export TASK4_PARALLEL=1
export TASK4_MAX_JOBS=6
conda run -n appbench --no-capture-output bash run_tasks/task4.sh deepseek

echo "==> Task4 oracle (deepseek)"
export OUTPUT_DIR="${EVAL}/task4_oracle/deepseek-chat"
export TASK4_EVAL_SUBDIR="task4_oracle"
export TASK4_APPEND=0
conda run -n appbench --no-capture-output bash run_tasks/task4_oracle.sh deepseek

echo "Done."
echo "  task3:        ${EVAL}/task3/deepseek-chat.jsonl"
echo "  task3_oracle: ${EVAL}/task3_oracle/deepseek-chat.jsonl"
echo "  task4:        ${EVAL}/task4/deepseek-chat/"
echo "  task4_oracle: ${EVAL}/task4_oracle/deepseek-chat/"

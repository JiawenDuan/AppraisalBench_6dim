#!/usr/bin/env bash
# dialog_v4 debug: generate Task2/4 questions (GPT-4o distractors) then run Task1 + Task2 eval.
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"

EXPERIMENT=atypical_appraisal_experiment
DIALOG="${EXPERIMENT}/debug/debug_dialog/dialog_v4.jsonl"
SCENARIOS="${EXPERIMENT}/combined_scenarios_stratified_one_per_pair.jsonl"
QUESTIONS="${EXPERIMENT}/debug/debug_eval/task24_question_v4"
TASK1_OUT="${EXPERIMENT}/debug/debug_eval/task1/gpt-4o_v4.jsonl"
TASK2_OUT="${EXPERIMENT}/debug/debug_eval/task2/gpt-4o_v4"

if [[ -f "$ROOT/run_tasks/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/run_tasks/.env"
  set +a
fi

fresh_args=()
if [[ "${FRESH:-1}" == "1" ]]; then
  fresh_args=(--fresh)
fi
echo "==> Generate questions via GPT-4o (NOT rule-based generate_task24_questions.py)"
echo "    16 scenarios x 6 dims x 3 distractors each"
conda run -n appbench --no-capture-output python "${EXPERIMENT}/debug/generate_debug_v4_questions_gpt4o.py" \
  --scenarios "$SCENARIOS" \
  --dialogs "$DIALOG" \
  --output-dir "$QUESTIONS" \
  --workers "${WORKERS:-16}" \
  "${fresh_args[@]}"

echo "==> Task1 emotion eval"
DIALOG_FILE="$DIALOG" \
SCENARIOS_FILE="$SCENARIOS" \
OUTPUT_FILE="$TASK1_OUT" \
TASK1_APPEND=0 \
conda run -n appbench --no-capture-output bash run_tasks/task1.sh openai

echo "==> Task2 appraisal MCQA eval"
QUESTION_DIR="$QUESTIONS" \
OUTPUT_DIR="$TASK2_OUT" \
TASK2_APPEND=0 \
TASK2_PARALLEL=1 \
TASK2_MAX_JOBS=6 \
conda run -n appbench --no-capture-output bash run_tasks/task2.sh openai

echo "Done."
echo "  questions: $QUESTIONS"
echo "  task1:     $TASK1_OUT"
echo "  task2:     $TASK2_OUT"

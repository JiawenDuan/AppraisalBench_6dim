#!/usr/bin/env bash
# core9_400_regen: Task2/4 questions (GPT-4o) + Task1 + Task2 eval.
# Dialogs must be 3-round (--max-rounds 3, default in generate_dialogs_concurrent.py).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

EXPERIMENT=atypical_appraisal_experiment
BASE="${EXPERIMENT}/output/core9_400_regen"
SCENARIOS="${BASE}/combined_scenarios.jsonl"
DIALOG="${BASE}/dialogs.jsonl"
QUESTIONS="${BASE}/task24_questions"
TASK1_OUT="${BASE}/eval/task1/gpt-4o.jsonl"
TASK2_OUT="${BASE}/eval/task2/gpt-4o"

if [[ -f "$ROOT/run_tasks/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/run_tasks/.env"
  set +a
fi

mkdir -p "${BASE}/eval/task1" "${BASE}/eval/task2"

if [[ "${FRESH:-1}" == "1" ]]; then
  mkdir -p "$QUESTIONS"
  for dim in attention certainty effort pleasantness responsibility_control circumstance; do
    rm -f "${QUESTIONS}/${dim}.jsonl"
  done
fi

echo "==> Verify 3-round dialogs (expect 6 turns per record)"
conda run -n appbench --no-capture-output python - <<'PY'
import json, sys
from pathlib import Path
p = Path("atypical_appraisal_experiment/output/core9_400_regen/dialogs.jsonl")
bad = []
for i, line in enumerate(p.open(), 1):
    r = json.loads(line)
    n = len(r.get("conversation") or [])
    if n != 6:
        bad.append((r.get("scenario_id"), n))
if bad:
    print(f"WARN: {len(bad)} dialogs not 6 turns (3 rounds); first 5:", bad[:5], file=sys.stderr)
else:
    print(f"OK: all {i} dialogs have 6 turns (3 rounds)")
PY

echo "==> Generate Task2/4 questions (GPT-4o distractors)"
conda run -n appbench --no-capture-output python "${EXPERIMENT}/generate_missing_task24_questions_gpt4o.py" \
  --scenarios "$SCENARIOS" \
  --dialogs "$DIALOG" \
  --output-dir "$QUESTIONS" \
  --workers "${WORKERS:-16}" \
  --model "${OPENAI_MODEL:-gpt-4o}"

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
TASK2_VALUES="${TASK2_VALUES:-0,3}" \
conda run -n appbench --no-capture-output bash run_tasks/task2.sh openai

echo "Done."
echo "  questions: $QUESTIONS"
echo "  task1:     $TASK1_OUT"
echo "  task2:     $TASK2_OUT"

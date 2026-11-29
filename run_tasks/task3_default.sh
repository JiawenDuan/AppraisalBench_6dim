#!/usr/bin/env bash
# Task 3 (default prompt): dialog + appraisal_expansion → emotion.
# Output: output/evaluation/task3/<model_leaf>.jsonl (override with OUTPUT_FILE or TASK3_OUTPUT_DIR).
# Same flags/env as task3.sh (TASK3_APPEND, DIALOG_FILE, …).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export EVAL_PROMPT="${EVAL_PROMPT:-task3/eval_emotion_dialog_plus_appraisal}"
export TASK3_OUTPUT_DIR="${TASK3_OUTPUT_DIR:-output/evaluation/task3}"
exec "$SCRIPT_DIR/task3.sh" "$@"

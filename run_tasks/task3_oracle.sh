#!/usr/bin/env bash
# Task 3 (oracle prompt): same pipeline as default, different instructions in
# evaluator/prompt/oracle/emotion_inference_oracle.txt
# Output: output/evaluation/task3_oracle/<model_leaf>.jsonl
#   (override with OUTPUT_FILE or TASK3_OUTPUT_DIR).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export EVAL_PROMPT="${EVAL_PROMPT:-oracle/emotion_inference_oracle}"
export TASK3_OUTPUT_DIR="${TASK3_OUTPUT_DIR:-output/evaluation/task3_oracle}"
exec "$SCRIPT_DIR/task3.sh" "$@"

#!/usr/bin/env bash
# Task 4 (oracle prompt): same appraisal MCQA as task4.sh, with gold emotion plus
# a typical appraisal profile for that emotion (evaluator/prompt/oracle/appraisal_inference_oracle.txt).
# Providers (same as task4.sh): bash run_tasks/task4_oracle.sh openai|deepseek|qwen
# Parallel: TASK4_PARALLEL=1 (openai/deepseek). For qwen, task4.sh defaults TASK4_PARALLEL=1
# unless you set TASK4_PARALLEL=0; batches of 3 by default (TASK4_MAX_JOBS).
# Output: output/evaluation/task4_oracle/<model_leaf>/ (override TASK4_EVAL_SUBDIR or OUTPUT_DIR).
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export EVAL_PROMPT="${EVAL_PROMPT:-oracle/appraisal_inference_oracle}"
export TASK4_EVAL_SUBDIR="${TASK4_EVAL_SUBDIR:-task4_oracle}"
exec "$SCRIPT_DIR/task4.sh" "$@"

#!/usr/bin/env bash
# Run Task1/2/3/4 plus Task3/4 oracle for typical or atypical data.
#
# Examples:
#   bash run_tasks/run_all_eval.sh --data-type atypical --model deepseek
#   bash run_tasks/run_all_eval.sh --data-type atypical --model gpt4o --fresh
#   bash run_tasks/run_all_eval.sh --data-type typical --model gpt-4o
#   bash run_tasks/run_all_eval.sh --data-type atypical --model deepseek-r1
#   bash run_tasks/run_all_eval.sh --data-type atypical --model glm5
#   bash run_tasks/run_all_eval.sh --data-type atypical --model qwen-plus
#   bash run_tasks/run_all_eval.sh --data-type atypical --model qwen3-max
#   bash run_tasks/run_all_eval.sh --data-type atypical --model qwen3.5-plus
#
# Optional:
#   TASKS=task1,task3 bash run_tasks/run_all_eval.sh --data-type atypical --model deepseek
#   TASK13_WORKERS=16 EVAL_API_RETRIES=3 TASK4_MAX_JOBS=4 bash run_tasks/run_all_eval.sh --data-type atypical --model gpt4o
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
DEFAULT_MODEL_ROOT="${MODEL_ROOT:-$ROOT/models}"

_preserve_task13_workers="${TASK13_WORKERS:-}"
_preserve_task2_max_jobs="${TASK2_MAX_JOBS:-}"
_preserve_task4_max_jobs="${TASK4_MAX_JOBS:-}"
if [[ -f "$ROOT/run_tasks/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/run_tasks/.env"
  set +a
fi
[[ -n "$_preserve_task13_workers" ]] && export TASK13_WORKERS="$_preserve_task13_workers"
[[ -n "$_preserve_task2_max_jobs" ]] && export TASK2_MAX_JOBS="$_preserve_task2_max_jobs"
[[ -n "$_preserve_task4_max_jobs" ]] && export TASK4_MAX_JOBS="$_preserve_task4_max_jobs"

usage() {
  cat >&2 <<'EOF'
Usage:
  bash run_tasks/run_all_eval.sh --data-type typical|atypical --model gpt4o|gpt-4o|deepseek|deepseek-r1|deepseek-v3.2|deepseek-v4-pro|glm5|minimax-m2.5|kimi-k2.6|qwen-plus|qwen3-max|qwen3.5-plus|qwen [--fresh]

Options:
  --data-type, --data_type, --data_taype
      Dataset preset. "atypical" uses:
        atypical/dialog/combined_scenarios.jsonl
        atypical/dialog/dialogs.jsonl
        atypical/evaluation/task24_question
      "typical" uses:
        output/seed2scenario/scenarios.jsonl
        output/dialog/gpt4o/dialog.jsonl
        output/evaluation/task2_question

  --model
      gpt4o / gpt-4o -> provider=openai, OPENAI_MODEL=gpt-4o
      deepseek       -> provider=deepseek, model=deepseek-chat
      deepseek-r1    -> provider=deepseek, model=deepseek-r1, key=DEEPSEEK_R1_KEY
      deepseek-v3.2  -> provider=deepseek, model=deepseek-v3.2, key=DEEPSEEK_V3_2_KEY
      deepseek-v4-pro -> provider=deepseek, model=deepseek-v4-pro, key=DEEPSEEK_V4_PRO_KEY
      glm5           -> provider=glm5 (Qubrid), model=zai-org/GLM-5, output=GLM-5, key=GLM5_KEY or QUBRID_API_KEY
      minimax-m2.5   -> provider=minimax-m2.5, API model=MiniMaxAI/MiniMax-M2.5, key=MINIMAX_M2_5_KEY
      kimi-k2.6      -> provider=kimi (Qubrid), API model=moonshotai/Kimi-K2.5, output=Kimi-K2.5
      qwen-plus      -> provider=qwen-plus (Qubrid), API model=Qwen/Qwen3-Plus, output=qwen-plus
      qwen3-max      -> provider=qwen3-max (Qubrid), API model=Qwen/Qwen3-Max, output=qwen3-max
      qwen3.5-plus   -> provider=qwen3.5-plus (Qubrid), API model=qwen3.5-plus, key=QWEN3_5_PLUS_KEY
      qwen           -> provider=qwen, model from QWEN_MODEL (local vLLM)

  --fresh
      Overwrite existing outputs for all tasks. Default is resume/append.

Environment overrides:
  SCENARIOS_FILE, DIALOG_FILE, QUESTION_DIR, OUTPUT_ROOT
  TASKS="task1,task2,task3,task4,task3_oracle,task4_oracle"
  TASK13_WORKERS, TASK1_WORKERS, TASK3_WORKERS
  EVAL_API_RETRIES, TASK2_MAX_JOBS, TASK4_MAX_JOBS
  EVAL_PROVIDER=bailian  route qwen/kimi/minimax via DashScope (百炼) instead of Qubrid
  TASK2_VALUES, TASK4_VALUES (default 0,3 for task2/task4/task4_oracle; set empty to evaluate all)
EOF
}

data_type=""
model_arg=""
fresh=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --data-type|--data_type|--data_taype)
      data_type="${2:-}"
      shift 2
      ;;
    --model)
      model_arg="${2:-}"
      shift 2
      ;;
    --fresh)
      fresh=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage
      exit 1
      ;;
  esac
done

if [[ -z "$data_type" || -z "$model_arg" ]]; then
  echo "Missing --data-type or --model." >&2
  usage
  exit 1
fi

data_type="${data_type,,}"
model_key="${model_arg,,}"

case "$data_type" in
  atypical)
    scenarios_file="${SCENARIOS_FILE:-atypical/dialog/combined_scenarios.jsonl}"
    dialog_file="${DIALOG_FILE:-atypical/dialog/dialogs.jsonl}"
    question_dir="${QUESTION_DIR:-atypical/evaluation/task24_question}"
    output_root="${OUTPUT_ROOT:-atypical/evaluation}"
    ;;
  typical)
    scenarios_file="${SCENARIOS_FILE:-output/seed2scenario/scenarios.jsonl}"
    dialog_file="${DIALOG_FILE:-output/dialog/gpt4o/dialog.jsonl}"
    question_dir="${QUESTION_DIR:-output/evaluation/task2_question}"
    output_root="${OUTPUT_ROOT:-output/evaluation}"
    ;;
  *)
    echo "Unknown data type: $data_type (use typical or atypical)" >&2
    exit 1
    ;;
esac

case "$model_key" in
  gpt4o|gpt-4o|openai)
    provider="openai"
    export OPENAI_MODEL="${OPENAI_MODEL:-gpt-4o}"
    model_leaf="${OPENAI_MODEL##*/}"
    ;;
  deepseek|deepseek-chat)
    provider="deepseek"
    export DEEPSEEK_MODEL="${DEEPSEEK_MODEL:-deepseek-chat}"
    model_leaf="${DEEPSEEK_MODEL##*/}"
    ;;
  deepseek-r1|r1)
    provider="deepseek"
    export DEEPSEEK_MODEL="deepseek-r1"
    if [[ -n "${DEEPSEEK_R1_KEY:-}" ]]; then
      export DEEPSEEK_API_KEY_OVERRIDE="$DEEPSEEK_R1_KEY"
    fi
    model_leaf="${DEEPSEEK_MODEL##*/}"
    ;;
  deepseek-v3.2|deepseek-v3_2|v3.2|v3_2)
    provider="deepseek"
    export DEEPSEEK_MODEL="deepseek-v3.2"
    if [[ -n "${DEEPSEEK_V3_2_KEY:-}" ]]; then
      export DEEPSEEK_API_KEY_OVERRIDE="$DEEPSEEK_V3_2_KEY"
    fi
    model_leaf="${DEEPSEEK_MODEL##*/}"
    ;;
  deepseek-v4-pro|v4-pro|v4pro)
    provider="deepseek"
    export DEEPSEEK_MODEL="deepseek-v4-pro"
    if [[ -n "${DEEPSEEK_V4_PRO_KEY:-}" ]]; then
      export DEEPSEEK_API_KEY_OVERRIDE="$DEEPSEEK_V4_PRO_KEY"
    fi
    model_leaf="${DEEPSEEK_MODEL##*/}"
    ;;
  deepseek-v4-flash|v4-flash|v4flash|flash)
    provider="deepseek"
    export DEEPSEEK_MODEL="deepseek-v4-flash"
    if [[ -n "${DEEPSEEK_V4_FLASH_KEY:-}" ]]; then
      export DEEPSEEK_API_KEY_OVERRIDE="$DEEPSEEK_V4_FLASH_KEY"
    elif [[ -n "${DEEPSEEK_V4_PRO_KEY:-}" ]]; then
      export DEEPSEEK_API_KEY_OVERRIDE="$DEEPSEEK_V4_PRO_KEY"
    fi
    model_leaf="${DEEPSEEK_V4_FLASH_OUTPUT_LEAF:-deepseek-v4-flash}"
    ;;
  glm5|glm-5)
    provider="glm5"
    export GLM5_MODEL="${GLM5_MODEL:-zai-org/GLM-5}"
    model_leaf="${GLM5_OUTPUT_LEAF:-GLM-5}"
    ;;
  minimax-m2.5|minimax-m2_5|minimax)
    provider="minimax-m2.5"
    export MINIMAX_M2_5_MODEL="${MINIMAX_M2_5_MODEL:-MiniMaxAI/MiniMax-M2.5}"
    model_leaf="${MINIMAX_M2_5_OUTPUT_LEAF:-MiniMax-M2.5}"
    ;;
  kimi-k2.6|kimi-k2_5|kimi-k2.5|kimi)
    provider="kimi-k2.6"
    export KIMI_K2_6_MODEL="${KIMI_K2_6_MODEL:-moonshotai/Kimi-K2.5}"
    model_leaf="${KIMI_K2_6_OUTPUT_LEAF:-Kimi-K2.5}"
    ;;
  qwen-plus)
    provider="qwen-plus"
    export QWEN_PLUS_MODEL="${QWEN_PLUS_MODEL:-Qwen/Qwen3-Plus}"
    model_leaf="${QWEN_PLUS_OUTPUT_LEAF:-qwen-plus}"
    ;;
  qwen3-max)
    provider="qwen3-max"
    export QWEN3_MAX_MODEL="${QWEN3_MAX_MODEL:-Qwen/Qwen3-Max}"
    model_leaf="${QWEN3_MAX_OUTPUT_LEAF:-qwen3-max}"
    ;;
  qwen3.5-plus|qwen3_5-plus|qwen35-plus)
    provider="qwen3.5-plus"
    export QWEN3_5_PLUS_MODEL="${QWEN3_5_PLUS_MODEL:-qwen3.5-plus}"
    model_leaf="${QWEN3_5_PLUS_OUTPUT_LEAF:-qwen3.5-plus}"
    ;;
  qwen)
    provider="qwen"
    export QWEN_MODEL="${QWEN_MODEL:-$DEFAULT_MODEL_ROOT/Qwen3-4B}"
    model_leaf="${QWEN_OUTPUT_LEAF:-${QWEN_MODEL##*/}}"
    ;;
  *)
    echo "Unknown model: $model_arg (supported: gpt4o, gpt-4o, deepseek, deepseek-r1, deepseek-v3.2, deepseek-v4-pro, deepseek-v4-flash, glm5, minimax-m2.5, kimi-k2.6, qwen-plus, qwen3-max, qwen3.5-plus, qwen)" >&2
    exit 1
    ;;
esac

# Optional: EVAL_PROVIDER=bailian -> DashScope compatible API (百炼).
if [[ "${EVAL_PROVIDER:-}" == "bailian" ]]; then
  case "$model_key" in
    kimi-k2.6|kimi-k2_5|kimi-k2.5|kimi)
      provider="bailian"
      export BAILIAN_MODEL="${BAILIAN_MODEL:-kimi-k2.5}"
      model_leaf="${KIMI_K2_6_OUTPUT_LEAF:-Kimi-K2.5}"
      ;;
    qwen-plus)
      provider="bailian"
      export BAILIAN_MODEL="${BAILIAN_MODEL:-qwen-plus}"
      model_leaf="${QWEN_PLUS_OUTPUT_LEAF:-qwen-plus}"
      ;;
    qwen3-max)
      provider="bailian"
      export BAILIAN_MODEL="${BAILIAN_MODEL:-qwen3-max}"
      model_leaf="${QWEN3_MAX_OUTPUT_LEAF:-qwen3-max}"
      ;;
    qwen3.5-plus|qwen3_5-plus|qwen35-plus)
      provider="bailian"
      export BAILIAN_MODEL="${BAILIAN_MODEL:-qwen3.5-plus}"
      model_leaf="${QWEN3_5_PLUS_OUTPUT_LEAF:-qwen3.5-plus}"
      ;;
    minimax-m2.5|minimax-m2_5|minimax)
      provider="bailian"
      export BAILIAN_MODEL="${BAILIAN_MODEL:-MiniMax-M2.5}"
      model_leaf="${MINIMAX_M2_5_OUTPUT_LEAF:-MiniMax-M2.5}"
      ;;
    *)
      echo "EVAL_PROVIDER=bailian: model=$model_arg keeps provider=$provider (not a Bailian-routed model)." >&2
      ;;
  esac
fi

[[ -f "$scenarios_file" ]] || { echo "Missing scenarios file: $scenarios_file" >&2; exit 1; }
[[ -f "$dialog_file" ]] || { echo "Missing dialog file: $dialog_file" >&2; exit 1; }
[[ -d "$question_dir" ]] || { echo "Missing question dir: $question_dir" >&2; exit 1; }

mkdir -p "$output_root"/{task1,task2,task3,task3_oracle,task4,task4_oracle}

append_flag=1
if [[ "$fresh" -eq 1 ]]; then
  append_flag=0
fi

task_csv="${TASKS:-task1,task2,task3,task4,task3_oracle,task4_oracle}"
IFS=',' read -r -a tasks <<< "$task_csv"

has_task() {
  local needle="$1"
  local task
  for task in "${tasks[@]}"; do
    task="${task//[[:space:]]/}"
    [[ "$task" == "$needle" ]] && return 0
  done
  return 1
}

preflight_deepseek_model() {
  [[ "$provider" == "deepseek" ]] || return 0
  [[ "${DEEPSEEK_PREFLIGHT:-1}" == "1" ]] || return 0

  local deepseek_key="${DEEPSEEK_API_KEY_OVERRIDE:-${DEEPSEEK_API_KEY:-}}"
  local deepseek_endpoint="${DEEPSEEK_BASE_URL:-https://api.deepseek.com/v1}"
  if [[ -z "$deepseek_key" ]]; then
    echo "Set DEEPSEEK_API_KEY in run_tasks/.env, or a model-specific key for $model_arg." >&2
    exit 1
  fi

  DEEPSEEK_PREFLIGHT_KEY="$deepseek_key" \
  DEEPSEEK_PREFLIGHT_ENDPOINT="$deepseek_endpoint" \
  DEEPSEEK_PREFLIGHT_MODEL="$DEEPSEEK_MODEL" \
  python3 - <<'PY'
import os
import sys

from openai import OpenAI

client = OpenAI(
    api_key=os.environ["DEEPSEEK_PREFLIGHT_KEY"],
    base_url=os.environ["DEEPSEEK_PREFLIGHT_ENDPOINT"],
    timeout=30.0,
)
model = os.environ["DEEPSEEK_PREFLIGHT_MODEL"]
try:
    client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Return exactly: ok"}],
        temperature=0,
        max_tokens=5,
    )
except Exception as exc:
    print(
        f"DeepSeek preflight failed for model={model}: {type(exc).__name__}: {exc}",
        file=sys.stderr,
    )
    print(
        "This usually means the selected key does not support that model name. "
        "Fix run_tasks/.env or use a supported --model before running the full eval.",
        file=sys.stderr,
    )
    sys.exit(1)
PY
}

preflight_qubrid_model() {
  case "$provider" in
    glm5|glm-5|minimax-m2.5|minimax-m2_5|minimax|qwen-plus|qwen3-max|qwen3.5-plus|qwen3_5-plus|qwen35-plus|kimi-k2.6|kimi-k2_5|kimi-k2.5|kimi-k2_6|kimi) ;;
    *) return 0 ;;
  esac
  [[ "${QUBRID_PREFLIGHT:-1}" == "1" ]] || return 0

  local qubrid_endpoint="${QUBRID_API_BASE:-https://platform.qubrid.com/v1}"
  local qubrid_key=""
  local qubrid_model=""
  case "$provider" in
    glm5|glm-5)
      qubrid_key="${GLM5_KEY:-${QUBRID_API_KEY:-}}"
      qubrid_model="${GLM5_MODEL:-zai-org/GLM-5}"
      ;;
    minimax-m2.5|minimax-m2_5|minimax)
      qubrid_key="${MINIMAX_M2_5_KEY:-${QUBRID_API_KEY:-}}"
      qubrid_model="${MINIMAX_M2_5_MODEL:-MiniMaxAI/MiniMax-M2.5}"
      ;;
    qwen-plus)
      qubrid_key="${QWEN_PLUS_KEY:-${QWEN3_5_PLUS_KEY:-${QUBRID_API_KEY:-}}}"
      qubrid_model="${QWEN_PLUS_MODEL:-Qwen/Qwen3-Plus}"
      ;;
    qwen3-max)
      qubrid_key="${QWEN3_MAX_KEY:-${QWEN3_5_PLUS_KEY:-${QUBRID_API_KEY:-}}}"
      qubrid_model="${QWEN3_MAX_MODEL:-Qwen/Qwen3-Max}"
      ;;
    qwen3.5-plus|qwen3_5-plus|qwen35-plus)
      qubrid_key="${QWEN3_5_PLUS_KEY:-${QUBRID_API_KEY:-}}"
      qubrid_model="${QWEN3_5_PLUS_MODEL:-qwen3.5-plus}"
      ;;
    kimi-k2.6|kimi-k2_5|kimi-k2.5|kimi-k2_6|kimi)
      qubrid_key="${KIMI_QUBRID_KEY:-${GLM5_KEY:-${QUBRID_API_KEY:-}}}"
      qubrid_model="${KIMI_K2_6_MODEL:-moonshotai/Kimi-K2.5}"
      ;;
  esac
  if [[ -z "$qubrid_key" ]]; then
    echo "Set the model-specific Qubrid key for $model_arg in run_tasks/.env." >&2
    exit 1
  fi

  QUBRID_PREFLIGHT_KEY="$qubrid_key" \
  QUBRID_PREFLIGHT_ENDPOINT="$qubrid_endpoint" \
  QUBRID_PREFLIGHT_MODEL="$qubrid_model" \
  python3 - <<'PY'
import os
import sys

from openai import OpenAI

client = OpenAI(
    api_key=os.environ["QUBRID_PREFLIGHT_KEY"],
    base_url=os.environ["QUBRID_PREFLIGHT_ENDPOINT"],
    timeout=60.0,
)
model = os.environ["QUBRID_PREFLIGHT_MODEL"]
try:
    client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Return exactly: ok"}],
        temperature=0,
        max_tokens=5,
    )
except Exception as exc:
    print(
        f"Qubrid preflight failed for model={model}: {type(exc).__name__}: {exc}",
        file=sys.stderr,
    )
    print(
        "Check QUBRID_API_BASE, the model-specific key, and *_MODEL in run_tasks/.env.",
        file=sys.stderr,
    )
    sys.exit(1)
PY
}

preflight_bailian_model() {
  case "$provider" in
    bailian) ;;
    *) return 0 ;;
  esac
  [[ "${BAILIAN_PREFLIGHT:-1}" == "1" ]] || return 0

  local bailian_endpoint="${BAILIAN_API_BASE:-https://dashscope.aliyuncs.com/compatible-mode/v1}"
  local bailian_key="${BAILIAN_API_KEY_OVERRIDE:-${BAILIAN_API_KEY:-${DASHSCOPE_API_KEY:-}}}"
  local bailian_model="${BAILIAN_MODEL:-}"
  if [[ -z "$bailian_key" ]]; then
    echo "Set DASHSCOPE_API_KEY (or BAILIAN_API_KEY) in run_tasks/.env for $model_arg." >&2
    exit 1
  fi
  if [[ -z "$bailian_model" ]]; then
    echo "BAILIAN_MODEL is not set for $model_arg." >&2
    exit 1
  fi

  BAILIAN_PREFLIGHT_KEY="$bailian_key" \
  BAILIAN_PREFLIGHT_ENDPOINT="$bailian_endpoint" \
  BAILIAN_PREFLIGHT_MODEL="$bailian_model" \
  python3 - <<'PY'
import os
import sys

from openai import OpenAI

client = OpenAI(
    api_key=os.environ["BAILIAN_PREFLIGHT_KEY"],
    base_url=os.environ["BAILIAN_PREFLIGHT_ENDPOINT"],
    timeout=60.0,
)
model = os.environ["BAILIAN_PREFLIGHT_MODEL"]
try:
    client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Return exactly: ok"}],
        temperature=0,
        max_tokens=5,
    )
except Exception as exc:
    print(
        f"Bailian preflight failed for model={model}: {type(exc).__name__}: {exc}",
        file=sys.stderr,
    )
    print(
        "Check BAILIAN_API_BASE, DASHSCOPE_API_KEY, and BAILIAN_MODEL in run_tasks/.env.",
        file=sys.stderr,
    )
    sys.exit(1)
PY
}

run_step() {
  local name="$1"
  shift
  echo
  echo "==> $name" >&2
  "$@"
}

echo "data_type=$data_type"
echo "provider=$provider model_leaf=$model_leaf${BAILIAN_MODEL:+ bailian_model=$BAILIAN_MODEL}"
echo "scenarios_file=$scenarios_file"
echo "dialog_file=$dialog_file"
echo "question_dir=$question_dir"
echo "output_root=$output_root"
echo "fresh=$fresh append=$append_flag"
echo "tasks=${tasks[*]}"

preflight_deepseek_model
preflight_qubrid_model
preflight_bailian_model

if has_task task1; then
  run_step "Task1 emotion recognition" env \
    DIALOG_FILE="$dialog_file" \
    SCENARIOS_FILE="$scenarios_file" \
    OUTPUT_FILE="$output_root/task1/${model_leaf}.jsonl" \
    TASK1_APPEND="$append_flag" \
    TASK1_WORKERS="${TASK1_WORKERS:-${TASK13_WORKERS:-8}}" \
    TASK1_SKIP_FAILED_AFTER_RETRY="${TASK1_SKIP_FAILED_AFTER_RETRY:-1}" \
    bash run_tasks/task1.sh "$provider"
fi

if has_task task2; then
  run_step "Task2 appraisal inference" env \
    DIALOG_FILE="$dialog_file" \
    QUESTION_DIR="$question_dir" \
    OUTPUT_DIR="$output_root/task2/${model_leaf}" \
    TASK2_VALUES="${TASK2_VALUES-0,3}" \
    TASK2_APPEND="$append_flag" \
    TASK2_SKIP_FAILED_AFTER_RETRY="${TASK2_SKIP_FAILED_AFTER_RETRY:-1}" \
    TASK2_PARALLEL="${TASK2_PARALLEL:-1}" \
    TASK2_MAX_JOBS="${TASK2_MAX_JOBS:-8}" \
    bash run_tasks/task2.sh "$provider"
fi

if has_task task3; then
  run_step "Task3 emotion recognition with appraisal" env \
    DIALOG_FILE="$dialog_file" \
    SCENARIOS_FILE="$scenarios_file" \
    OUTPUT_FILE="$output_root/task3/${model_leaf}.jsonl" \
    TASK3_OUTPUT_DIR="$output_root/task3" \
    TASK3_APPEND="$append_flag" \
    TASK3_WORKERS="${TASK3_WORKERS:-${TASK13_WORKERS:-8}}" \
    bash run_tasks/task3.sh "$provider"
fi

if has_task task4; then
  run_step "Task4 appraisal inference with emotion" env \
    DIALOG_FILE="$dialog_file" \
    QUESTION_DIR="$question_dir" \
    OUTPUT_DIR="$output_root/task4/${model_leaf}" \
    TASK4_EVAL_SUBDIR="task4" \
    TASK4_VALUES="${TASK4_VALUES-${TASK2_VALUES-0,3}}" \
    TASK4_APPEND="$append_flag" \
    TASK4_SKIP_FAILED_AFTER_RETRY="${TASK4_SKIP_FAILED_AFTER_RETRY:-1}" \
    TASK4_PARALLEL="${TASK4_PARALLEL:-1}" \
    TASK4_MAX_JOBS="${TASK4_MAX_JOBS:-8}" \
    bash run_tasks/task4.sh "$provider"
fi

if has_task task3_oracle; then
  run_step "Task3 oracle emotion recognition" env \
    DIALOG_FILE="$dialog_file" \
    SCENARIOS_FILE="$scenarios_file" \
    OUTPUT_FILE="$output_root/task3_oracle/${model_leaf}.jsonl" \
    TASK3_OUTPUT_DIR="$output_root/task3_oracle" \
    TASK3_APPEND="$append_flag" \
    TASK3_WORKERS="${TASK3_WORKERS:-${TASK13_WORKERS:-8}}" \
    bash run_tasks/task3_oracle.sh "$provider"
fi

if has_task task4_oracle; then
  run_step "Task4 oracle appraisal inference" env \
    DIALOG_FILE="$dialog_file" \
    QUESTION_DIR="$question_dir" \
    OUTPUT_DIR="$output_root/task4_oracle/${model_leaf}" \
    TASK4_EVAL_SUBDIR="task4_oracle" \
    TASK4_VALUES="${TASK4_VALUES-${TASK2_VALUES-0,3}}" \
    TASK4_APPEND="$append_flag" \
    TASK4_SKIP_FAILED_AFTER_RETRY="${TASK4_SKIP_FAILED_AFTER_RETRY:-1}" \
    TASK4_PARALLEL="${TASK4_PARALLEL:-1}" \
    TASK4_MAX_JOBS="${TASK4_MAX_JOBS:-8}" \
    bash run_tasks/task4_oracle.sh "$provider"
fi

echo
echo "Done. Outputs under: $output_root"

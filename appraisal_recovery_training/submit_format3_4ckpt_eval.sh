#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
ROOT="$(cd "$PROJECT_ROOT/.." && pwd)"
MODEL_ROOT="${MODEL_ROOT:-$ROOT/models}"
CKPT_ROOT="$PROJECT_ROOT/checkpoints-format3"
SBATCH_SCRIPT="$PROJECT_ROOT/sbatch_run_eval_checkpoint.sh"

# Four jobs -> four ports (use wide gaps to avoid internal rendezvous collisions).
PORTS=(8301 8321 8341 8361)

dry_run=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry_run=1 ;;
    *)
      echo "Unknown arg: $arg" >&2
      exit 1
      ;;
  esac
done

[[ -f "$SBATCH_SCRIPT" ]] || { echo "Missing sbatch script: $SBATCH_SCRIPT" >&2; exit 1; }

# Explicit four format3 checkpoints (checkpoint-100 preferred).
dirs=(
  "$CKPT_ROOT/art-sft-Qwen3-4B-format3-atypical-only"
  "$CKPT_ROOT/art-sft-Qwen3-4B-format3-mixed"
  "$CKPT_ROOT/art-sft-Qwen3-8B-format3-atypical-only"
  "$CKPT_ROOT/art-sft-Qwen3-8B-format3-mixed"
)

if [[ ${#dirs[@]} -ne 4 ]]; then
  echo "Expected exactly 4 checkpoint groups." >&2
  exit 1
fi

pick_adapter_path() {
  local d="$1"
  if [[ -d "$d/checkpoint-100" ]]; then
    printf '%s\n' "$d/checkpoint-100"
  else
    printf '%s\n' "$d"
  fi
}

pick_base_model() {
  local d="$1"
  local name
  name="$(basename "$d")"
  if [[ "$name" == *"Qwen3-4B"* ]]; then
    printf '%s\n' "$MODEL_ROOT/Qwen3-4B"
  elif [[ "$name" == *"Qwen3-8B"* ]]; then
    printf '%s\n' "$MODEL_ROOT/Qwen3-8B"
  else
    echo "Cannot infer base model from: $name" >&2
    return 1
  fi
}

build_model_name() {
  local d="$1"
  local base
  base="$(basename "$d")"
  if [[ -d "$d/checkpoint-100" ]]; then
    printf '%s\n' "${base}-ckpt100"
  else
    printf '%s\n' "$base"
  fi
}

echo "Submitting 4 format3 checkpoint eval jobs (task1/task2, thinking mode ON)"
echo "Checkpoint root: $CKPT_ROOT"
echo

for i in "${!dirs[@]}"; do
  d="${dirs[$i]}"
  port="${PORTS[$i]}"
  start_delay_sec="$((i * 20))"

  [[ -d "$d" ]] || { echo "Missing checkpoint group: $d" >&2; exit 1; }

  adapter_path="$(pick_adapter_path "$d")"
  base_model="$(pick_base_model "$d")"
  model_name="$(build_model_name "$d")"

  [[ -d "$adapter_path" ]] || { echo "Missing adapter path: $adapter_path" >&2; exit 1; }
  [[ -d "$base_model" ]] || { echo "Missing base model path: $base_model" >&2; exit 1; }

  job_name="eval_${model_name//[^a-zA-Z0-9]/_}"

  export_arg="ALL,BASE_MODEL=$base_model,LORA_ADAPTER_PATH=$adapter_path,MODEL_NAME=$model_name,VLLM_PORT=$port,VLLM_REASONING_PARSER=qwen3,EVAL_ENABLE_THINKING=1,START_DELAY_SEC=$start_delay_sec"
  cmd=(sbatch --job-name "$job_name" --export "$export_arg" "$SBATCH_SCRIPT")

  echo "[$((i + 1))/4] $model_name"
  echo "  base_model   : $base_model"
  echo "  adapter_path : $adapter_path"
  echo "  vllm_port    : $port"
  echo "  start_delay  : ${start_delay_sec}s"
  printf '  cmd          : '
  printf '%q ' "${cmd[@]}"
  echo

  if (( ! dry_run )); then
    "${cmd[@]}"
  fi
  echo
done

if (( dry_run )); then
  echo "Dry-run only. Re-run without --dry-run to submit."
else
  echo "Submitted 4 jobs. Check with:"
  echo "  squeue -u \$USER | rg eval_"
fi

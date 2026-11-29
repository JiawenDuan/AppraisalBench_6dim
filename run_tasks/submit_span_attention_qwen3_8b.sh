#!/bin/bash
# Submit Qwen3-8B span-attention runs as two Slurm jobs.
#
# Outputs:
#   congruent   -> ${OUTPUT_ROOT}/congruent
#   incongruent -> ${OUTPUT_ROOT}/incongruent
#
# Usage:
#   bash run_tasks/submit_span_attention_qwen3_8b.sh
#   bash run_tasks/submit_span_attention_qwen3_8b.sh --dry-run
#   bash run_tasks/submit_span_attention_qwen3_8b.sh --timestamp-output --save-all-layers
#   bash run_tasks/submit_span_attention_qwen3_8b.sh --timestamp-output --output-prefix qwen3-8b-neutral --save-all-layers --save-neutral-baseline
#   bash run_tasks/submit_span_attention_qwen3_8b.sh --output-root output/attention_analysis/qwen3-8b-20260601-1400 --save-all-layers
#
# Extra arguments are passed through to run_span_attention.py, e.g.
#   bash run_tasks/submit_span_attention_qwen3_8b.sh --limit-total 10

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SCRIPT="$ROOT/run_tasks/sbatch_span_attention_qwen3_8b.sh"
MODEL_PATH="${MODEL_PATH:-${MODEL_ROOT:-$ROOT/models}/Qwen3-8B}"

dry_run=0
timestamp_output=0
OUTPUT_ROOT="${OUTPUT_ROOT:-output/attention_analysis/qwen3_8b}"
OUTPUT_PREFIX="${OUTPUT_PREFIX:-qwen3-8b}"
filtered_args=()
while (($#)); do
  case "$1" in
    --dry-run)
      dry_run=1
      shift
      ;;
    --timestamp-output)
      timestamp_output=1
      shift
      ;;
    --output-root)
      if (($# < 2)); then
        echo "ERROR: --output-root requires a value" >&2
        exit 2
      fi
      OUTPUT_ROOT="$2"
      shift 2
      ;;
    --output-prefix)
      if (($# < 2)); then
        echo "ERROR: --output-prefix requires a value" >&2
        exit 2
      fi
      OUTPUT_PREFIX="$2"
      shift 2
      ;;
    *)
      filtered_args+=("$1")
      shift
      ;;
  esac
done

if (( timestamp_output )); then
  OUTPUT_ROOT="output/attention_analysis/${OUTPUT_PREFIX}-$(date +%Y%m%d-%H%M)"
fi

build_sbatch_cmd() {
  local condition="$1"
  local port="$2"
  local out_dir="$3"
  SBATCH_CMD=(
    sbatch
    --job-name="qwen3_attn_${condition}"
    --export=ALL,CONDITION="$condition",MODEL_PATH="$MODEL_PATH",OUTPUT_DIR="$out_dir",ATTENTION_PORT="$port",MASTER_PORT="$port",PORT="$port"
    "$SCRIPT"
  )
  if (( ${#filtered_args[@]} )); then
    SBATCH_CMD+=("${filtered_args[@]}")
  fi
}

print_plan() {
  local condition="$1"
  local port="$2"
  local out_dir="$3"
  build_sbatch_cmd "$condition" "$port" "$out_dir"
  echo "  ${condition}  port=${port}  out=${out_dir}"
  printf "             "
  printf "%q " "${SBATCH_CMD[@]}"
  echo
}

submit_one() {
  build_sbatch_cmd "$@"
  "${SBATCH_CMD[@]}" | awk '{print $4}'
}

CONGRUENT_OUT="${OUTPUT_ROOT%/}/congruent"
INCONGRUENT_OUT="${OUTPUT_ROOT%/}/incongruent"
CONGRUENT_PORT="${CONGRUENT_PORT:-8201}"
INCONGRUENT_PORT="${INCONGRUENT_PORT:-8202}"

echo "Qwen3-8B span attention: submit congruent + incongruent"
echo "OUTPUT_ROOT=${OUTPUT_ROOT%/}"
echo ""

if (( dry_run )); then
  print_plan congruent "$CONGRUENT_PORT" "$CONGRUENT_OUT"
  print_plan incongruent "$INCONGRUENT_PORT" "$INCONGRUENT_OUT"
  echo ""
  echo "Dry-run only. Re-run without --dry-run to submit."
  exit 0
fi

J1="$(submit_one congruent "$CONGRUENT_PORT" "$CONGRUENT_OUT")"
echo "congruent    job=${J1}  port=${CONGRUENT_PORT}  out=${CONGRUENT_OUT}"

J2="$(submit_one incongruent "$INCONGRUENT_PORT" "$INCONGRUENT_OUT")"
echo "incongruent  job=${J2}  port=${INCONGRUENT_PORT}  out=${INCONGRUENT_OUT}"

echo ""
echo "Submitted. Monitor:"
echo "  squeue -u \$USER -n qwen3_attn_congruent,qwen3_attn_incongruent"
echo "Logs:"
echo "  run_tasks/logs/span_attention_qwen3_attn_congruent_<jobid>.out"
echo "  run_tasks/logs/span_attention_qwen3_attn_incongruent_<jobid>.out"

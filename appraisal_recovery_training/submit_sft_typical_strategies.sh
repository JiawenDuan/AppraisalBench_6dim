#!/usr/bin/env bash
# Submit typical-only and mixed appraisal-recovery SFT jobs.
#
# Usage:
#   bash appraisal_recovery_training/submit_sft_typical_strategies.sh --dry-run
#   bash appraisal_recovery_training/submit_sft_typical_strategies.sh

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
ROOT="$(cd "$PROJECT_ROOT/.." && pwd)"
SCRIPT="$PROJECT_ROOT/sbatch_sft_qwen3_8b.sh"

dry_run=0
for arg in "$@"; do
  case "$arg" in
    --dry-run) dry_run=1 ;;
    *)
      echo "Unknown argument: $arg" >&2
      exit 1
      ;;
  esac
done

build_cmd() {
  local name="$1"
  local data_path="$2"
  local output_dir="$3"
  SBATCH_CMD=(
    sbatch
    --job-name="$name"
    --export="ALL,DATA_PATH=${data_path},OUTPUT_DIR=${output_dir}"
    "$SCRIPT"
  )
}

print_cmd() {
  printf '%q ' "${SBATCH_CMD[@]}"
  echo
}

submit_job() {
  "${SBATCH_CMD[@]}" | awk '{print $4}'
}

typical_data="$PROJECT_ROOT/data/appraisal_recovery_sft_typical_5of8/train_dialog_question_to_appraisal.json"
typical_out="$PROJECT_ROOT/checkpoints/art-sft-Qwen3-8B-typical-5of8"
mixed_data="$PROJECT_ROOT/data/appraisal_recovery_sft_mixed_atypical_typical_5of8/train_dialog_question_to_appraisal.json"
mixed_out="$PROJECT_ROOT/checkpoints/art-sft-Qwen3-8B-mixed-atypical-typical-5of8"

[[ -f "$typical_data" ]] || { echo "Missing $typical_data" >&2; exit 1; }
[[ -f "$mixed_data" ]] || { echo "Missing $mixed_data" >&2; exit 1; }

echo "Submitting Qwen3-8B appraisal-recovery SFT strategies"
echo

build_cmd "art_typical_5of8" "$typical_data" "$typical_out"
echo "Typical-only:"
print_cmd
if (( ! dry_run )); then
  typical_job="$(submit_job)"
  echo "  job=${typical_job}"
fi

echo
build_cmd "art_mixed_5of8" "$mixed_data" "$mixed_out"
echo "Mixed atypical+typical:"
print_cmd
if (( ! dry_run )); then
  mixed_job="$(submit_job)"
  echo "  job=${mixed_job}"
fi

echo
if (( dry_run )); then
  echo "Dry-run only. Re-run without --dry-run to submit."
else
  echo "Submitted. Monitor with:"
  echo "  squeue -u \$USER -n art_typical_5of8,art_mixed_5of8"
fi

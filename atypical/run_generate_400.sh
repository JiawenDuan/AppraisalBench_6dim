#!/usr/bin/env bash
# Generate 400 core9 atypical scenarios + 4-round dialogs (GPT-4o, 16 workers).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

OUT="${ROOT}/atypical/dialog"
EXPERIMENT=atypical_appraisal_experiment

if [[ -f "$ROOT/run_tasks/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT/run_tasks/.env"
  set +a
fi

mkdir -p "$OUT"

echo "==> [1/2] Generate 400 scenarios (current atypical prompts, gpt-4o, workers=16)"
conda run -n appbench --no-capture-output python "${EXPERIMENT}/generate_core9_400_scenarios.py" \
  --count 400 \
  --out-dir "$OUT" \
  --manifest "$OUT/sample_manifest.jsonl" \
  --fresh \
  --workers 16 \
  --provider openai \
  --model "${OPENAI_MODEL:-gpt-4o}" \
  --sample-seed 42

echo "==> [2/2] Generate 4-round dialogs (responder-first, gpt-4o, workers=16)"
conda run -n appbench --no-capture-output python "${EXPERIMENT}/generate_dialogs_concurrent.py" \
  --scenario-file "$OUT/combined_scenarios.jsonl" \
  --output-file "$OUT/dialogs.jsonl" \
  --log-file "$OUT/dialog_generation_log.jsonl" \
  --fresh \
  --responder-first \
  --max-rounds 4 \
  --workers 16 \
  --provider openai \
  --model "${OPENAI_MODEL:-gpt-4o}"

echo "==> Verify 4-round dialogs (expect 8 turns per record)"
conda run -n appbench --no-capture-output python - <<'PY'
import json
from pathlib import Path
p = Path("atypical/dialog/dialogs.jsonl")
bad = []
for i, line in enumerate(p.open(), 1):
    r = json.loads(line)
    n = len(r.get("conversation") or [])
    if n != 8:
        bad.append((r.get("scenario_id"), n))
print(f"total={i} bad_turn_count={len(bad)}")
if bad:
    print("first bad:", bad[:5])
    raise SystemExit(1)
print("OK: all dialogs have 8 turns (4 rounds)")
PY

echo "Done."
echo "  scenarios: $OUT/combined_scenarios.jsonl"
echo "  dialogs:   $OUT/dialogs.jsonl"

#!/usr/bin/env bash
# Advanced dialog only: Experiencer (GPT) + Responder (GPT).
# OpenAI-compatible client: same usage as api.openai.com, set base_url to the relay gateway.
# CLI flags remain --user_* / --assistant_* (run_dialog.py); mapping is documented below.

set -euo pipefail

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
cd "$REPO_ROOT" || exit 1

# Optional: OPENAI_API_KEY / OPENAI_BASE_URL (same names as official OpenAI SDK env overrides).
if [[ -f "$REPO_ROOT/run_tasks/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$REPO_ROOT/run_tasks/.env"
  set +a
fi

experiencer_prompt="experiencer.txt"
responder_prompt="responder.txt"
scenario_file="output/seed2scenario/scenarios_gpt4o_6dim.jsonl"
output_file="output/dialog/gpt4o/dialog.jsonl"

experiencer_model="gpt-4o"
responder_model="gpt-4o"
# Relay default; override with OPENAI_BASE_URL or GPT_API_BASE_URL.
DEFAULT_OPENAI_BASE_URL="http://35.164.11.19:3887/v1"
endpoint_experiencer="${OPENAI_BASE_URL:-${GPT_API_BASE_URL:-$DEFAULT_OPENAI_BASE_URL}}"
endpoint_responder="${OPENAI_BASE_URL:-${GPT_API_BASE_URL:-$DEFAULT_OPENAI_BASE_URL}}"
experiencer_api_key="${OPENAI_API_KEY:-}"
responder_api_key="${ASSISTANT_OPENAI_API_KEY:-${OPENAI_API_KEY:-}}"

max_rounds=3

python3 interaction/run_dialog.py \
  --dialog_mode advanced \
  --user_prompt "interaction/prompt/$experiencer_prompt" \
  --assistant_prompt "interaction/prompt/$responder_prompt" \
  --scenario_file "$scenario_file" \
  --output_file "$output_file" \
  --user_model "$experiencer_model" \
  --assistant_model "$responder_model" \
  --vllm_endpoint_user "$endpoint_experiencer" \
  --vllm_endpoint_assistant "$endpoint_responder" \
  --user_api_key "$experiencer_api_key" \
  --assistant_api_key "$responder_api_key" \
  --max_rounds "$max_rounds"

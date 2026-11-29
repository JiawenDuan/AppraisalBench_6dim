#!/bin/bash
# Submit 3 typical Qwen3-8B-thinking shards (max 3 concurrent vLLM on 3 GPUs).
#
# shard1 + shard2 start immediately; shard3 waits (SLURM afterany) until ANY of:
#   - shard1, shard2, or a running qwen3_atyp_thk job finishes
#
# Split (~3687 API calls each):
#   shard1  port 8101  task1 + task4
#   shard2  port 8102  task2 + task3_oracle
#   shard3  port 8103  task3 + task4_oracle  (deferred)
#
# Usage:
#   bash run_tasks/submit_qwen3_8b_thinking_typical_3gpu.sh
#   bash run_tasks/submit_qwen3_8b_thinking_typical_3gpu.sh --fresh

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

SCRIPT="$ROOT/run_tasks/sbatch_qwen3_8b_thinking_typical_shard.sh"
extra_args=("$@")

submit_shard_now() {
  local name="$1"
  local port="$2"
  local tasks="$3"
  sbatch \
    --job-name="qwen3_${name}" \
    --export=ALL,SHARD_NAME="$name",QWEN_PORT="$port",TASKS="${tasks}" \
    "$SCRIPT" "${extra_args[@]}"
}

job_id_from_sbatch() {
  awk '{print $4}'
}

J1="$(submit_shard_now shard1 8101 "task1;task4" | job_id_from_sbatch)"
J2="$(submit_shard_now shard2 8102 "task2;task3_oracle" | job_id_from_sbatch)"

deps=("${J1}" "${J2}")
while read -r jid jname; do
  [[ -z "$jid" ]] && continue
  [[ "$jname" == "qwen3_atyp_thk" ]] && deps+=("$jid")
done < <(squeue -u "$USER" -h -o "%i %j" 2>/dev/null || true)

dep_list=$(IFS=:; echo "${deps[*]}")
echo "shard3 deferred until afterany: ${dep_list//:/, }"

J3="$(sbatch \
  --dependency="afterany:${dep_list}" \
  --job-name="qwen3_shard3" \
  --export=ALL,SHARD_NAME=shard3,QWEN_PORT=8103,TASKS='task3;task4_oracle' \
  "$SCRIPT" "${extra_args[@]}" | job_id_from_sbatch)"

echo "Submitted shard1=$J1 shard2=$J2 shard3=$J3 (shard3 waits for a free GPU slot)."

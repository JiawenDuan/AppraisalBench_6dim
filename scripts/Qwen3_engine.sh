#!/bin/bash
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}"
tensor_parallel_size="${TENSOR_PARALLEL_SIZE:-1}"
port="${QWEN_PORT:-8100}"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
model_base_path="${MODEL_ROOT:-$ROOT/models}"
model_name_or_path="${QWEN_MODEL:-$model_base_path/Qwen3-8B}"
qwen_lora_path="${QWEN_LORA_PATH:-}"
qwen_lora_name="${QWEN_LORA_NAME:-qwen-lora}"
# QWEN_THINKING=1: default Qwen3 template + reasoning parser (thinking on).
# QWEN_THINKING=0: force non-thinking via custom chat template (legacy eval default).
QWEN_THINKING="${QWEN_THINKING:-0}"
max_model_len="${VLLM_MAX_MODEL_LEN:-16384}"
gpu_memory_utilization="${GPU_MEMORY_UTILIZATION:-0.90}"

extra_args=()
if [[ "$QWEN_THINKING" == "1" ]]; then
  extra_args+=(--reasoning-parser qwen3)
  echo "Starting vllm (thinking mode) for $model_name_or_path on port $port..."
else
  extra_args+=(--chat-template scripts/qwen3_nonthinking.jinja)
  echo "Starting vllm (non-thinking) for $model_name_or_path on port $port..."
fi
if [[ -n "$qwen_lora_path" ]]; then
  extra_args+=(--enable-lora --lora-modules "${qwen_lora_name}=${qwen_lora_path}")
  echo "Loading LoRA adapter ${qwen_lora_name} from ${qwen_lora_path}"
fi

python -m vllm.entrypoints.openai.api_server \
    --model "$model_name_or_path" \
    "${extra_args[@]}" \
    --port "$port" \
    --tensor-parallel-size "$tensor_parallel_size" \
    --gpu-memory-utilization "$gpu_memory_utilization" \
    --max-model-len "$max_model_len" \
    --max-num-seqs 4 \
    --api-key "EMPTY"

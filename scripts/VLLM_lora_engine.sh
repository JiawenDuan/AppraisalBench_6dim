#!/bin/bash
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}"

tensor_parallel_size="${TENSOR_PARALLEL_SIZE:-1}"
port="${VLLM_PORT:-${QWEN_PORT:-8100}}"
model_name_or_path="${VLLM_MODEL:?Set VLLM_MODEL to a base model path}"
lora_path="${VLLM_LORA_PATH:-${QWEN_LORA_PATH:-}}"
lora_name="${VLLM_LORA_NAME:-${QWEN_LORA_NAME:-vllm-lora}}"
max_model_len="${VLLM_MAX_MODEL_LEN:-16384}"
gpu_memory_utilization="${GPU_MEMORY_UTILIZATION:-0.90}"

extra_args=()
if [[ -n "${VLLM_CHAT_TEMPLATE:-}" ]]; then
  extra_args+=(--chat-template "$VLLM_CHAT_TEMPLATE")
fi
if [[ -n "${VLLM_REASONING_PARSER:-}" && "${VLLM_REASONING_PARSER}" != "none" ]]; then
  extra_args+=(--reasoning-parser "$VLLM_REASONING_PARSER")
fi
if [[ -n "$lora_path" ]]; then
  extra_args+=(--enable-lora --lora-modules "${lora_name}=${lora_path}")
  echo "Loading LoRA adapter ${lora_name} from ${lora_path}"
fi

echo "Starting generic vLLM for ${model_name_or_path} on port ${port}..."
python -m vllm.entrypoints.openai.api_server \
    --model "$model_name_or_path" \
    "${extra_args[@]}" \
    --port "$port" \
    --tensor-parallel-size "$tensor_parallel_size" \
    --gpu-memory-utilization "$gpu_memory_utilization" \
    --max-model-len "$max_model_len" \
    --max-num-seqs 4 \
    --api-key "EMPTY"

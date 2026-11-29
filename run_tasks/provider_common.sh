#!/usr/bin/env bash
# Shared OpenAI-compatible provider setup for eval task scripts.

configure_eval_provider() {
  local provider="$1"
  local qwen_default_base="${2:-http://127.0.0.1:8100/v1}"
  local repo_root
  repo_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
  local qwen_default_model="${3:-${MODEL_ROOT:-$repo_root/models}/Qwen3-4B}"

  case "$provider" in
    deepseek)
      vllm_endpoint="${DEEPSEEK_BASE_URL:-https://api.deepseek.com/v1}"
      eval_model="${DEEPSEEK_MODEL:-deepseek-chat}"
      export OPENAI_API_KEY="${DEEPSEEK_API_KEY_OVERRIDE:-${DEEPSEEK_API_KEY:-}}"
      if [[ -z "$OPENAI_API_KEY" ]]; then
        echo "Set DEEPSEEK_API_KEY in run_tasks/.env (or export it) for provider=deepseek" >&2
        return 1
      fi
      ;;
    openai)
      vllm_endpoint="${OPENAI_BASE_URL:-http://35.164.11.19:3887/v1}"
      eval_model="${OPENAI_MODEL:-gpt-4o}"
      if [[ -z "${OPENAI_API_KEY:-}" ]]; then
        echo "Set OPENAI_API_KEY in run_tasks/.env for provider=openai" >&2
        return 1
      fi
      ;;
    qwen)
      export QWEN_BASE_URL="${QWEN_BASE_URL:-$qwen_default_base}"
      export QWEN_API_KEY="${QWEN_API_KEY:-EMPTY}"
      export QWEN_MODEL="${QWEN_MODEL:-$qwen_default_model}"
      vllm_endpoint="$QWEN_BASE_URL"
      if [[ -n "${QWEN_EVAL_MODEL:-}" ]]; then
        eval_model="$QWEN_EVAL_MODEL"
      elif [[ -n "${QWEN_LORA_PATH:-}" ]]; then
        eval_model="${QWEN_LORA_NAME:-qwen-lora}"
      else
        eval_model="$QWEN_MODEL"
      fi
      export OPENAI_API_KEY="$QWEN_API_KEY"
      ;;
    bailian)
      vllm_endpoint="${BAILIAN_API_BASE:-https://dashscope.aliyuncs.com/compatible-mode/v1}"
      eval_model="${BAILIAN_MODEL:?Set BAILIAN_MODEL before using provider=bailian}"
      export OPENAI_API_KEY="${BAILIAN_API_KEY_OVERRIDE:-${BAILIAN_API_KEY:-${DASHSCOPE_API_KEY:-}}}"
      if [[ -z "$OPENAI_API_KEY" ]]; then
        echo "Set BAILIAN_API_KEY_OVERRIDE, BAILIAN_API_KEY, or DASHSCOPE_API_KEY for provider=bailian" >&2
        return 1
      fi
      ;;
    glm5|glm-5)
      vllm_endpoint="${QUBRID_API_BASE:-https://platform.qubrid.com/v1}"
      eval_model="${GLM5_MODEL:-zai-org/GLM-5}"
      export OPENAI_API_KEY="${GLM5_KEY:-${QUBRID_API_KEY:-}}"
      if [[ -z "$OPENAI_API_KEY" ]]; then
        echo "Set GLM5_KEY (or QUBRID_API_KEY) in run_tasks/.env for provider=glm5" >&2
        return 1
      fi
      ;;
    minimax-m2.5|minimax-m2_5|minimax)
      vllm_endpoint="${QUBRID_API_BASE:-https://platform.qubrid.com/v1}"
      eval_model="${MINIMAX_M2_5_MODEL:-MiniMaxAI/MiniMax-M2.5}"
      export OPENAI_API_KEY="${MINIMAX_M2_5_KEY:-${QUBRID_API_KEY:-}}"
      if [[ -z "$OPENAI_API_KEY" ]]; then
        echo "Set MINIMAX_M2_5_KEY (or QUBRID_API_KEY) in run_tasks/.env for provider=minimax-m2.5" >&2
        return 1
      fi
      ;;
    qwen-plus)
      vllm_endpoint="${QUBRID_API_BASE:-https://platform.qubrid.com/v1}"
      eval_model="${QWEN_PLUS_MODEL:-Qwen/Qwen3-Plus}"
      export OPENAI_API_KEY="${QWEN_PLUS_KEY:-${QWEN3_5_PLUS_KEY:-${QUBRID_API_KEY:-}}}"
      if [[ -z "$OPENAI_API_KEY" ]]; then
        echo "Set QWEN_PLUS_KEY (or QWEN3_5_PLUS_KEY / QUBRID_API_KEY) in run_tasks/.env for provider=qwen-plus" >&2
        return 1
      fi
      ;;
    qwen3-max)
      vllm_endpoint="${QUBRID_API_BASE:-https://platform.qubrid.com/v1}"
      eval_model="${QWEN3_MAX_MODEL:-Qwen/Qwen3-Max}"
      export OPENAI_API_KEY="${QWEN3_MAX_KEY:-${QWEN3_5_PLUS_KEY:-${QUBRID_API_KEY:-}}}"
      if [[ -z "$OPENAI_API_KEY" ]]; then
        echo "Set QWEN3_MAX_KEY (or QWEN3_5_PLUS_KEY / QUBRID_API_KEY) in run_tasks/.env for provider=qwen3-max" >&2
        return 1
      fi
      ;;
    qwen3.5-plus|qwen3_5-plus|qwen35-plus)
      vllm_endpoint="${QUBRID_API_BASE:-https://platform.qubrid.com/v1}"
      eval_model="${QWEN3_5_PLUS_MODEL:-qwen3.5-plus}"
      export OPENAI_API_KEY="${QWEN3_5_PLUS_KEY:-${QUBRID_API_KEY:-}}"
      if [[ -z "$OPENAI_API_KEY" ]]; then
        echo "Set QWEN3_5_PLUS_KEY (or QUBRID_API_KEY) in run_tasks/.env for provider=qwen3.5-plus" >&2
        return 1
      fi
      ;;
    kimi-k2.6|kimi-k2_5|kimi-k2.5|kimi-k2_6|kimi)
      vllm_endpoint="${QUBRID_API_BASE:-https://platform.qubrid.com/v1}"
      eval_model="${KIMI_K2_6_MODEL:-moonshotai/Kimi-K2.5}"
      export OPENAI_API_KEY="${KIMI_QUBRID_KEY:-${GLM5_KEY:-${QUBRID_API_KEY:-}}}"
      if [[ -z "$OPENAI_API_KEY" ]]; then
        echo "Set KIMI_QUBRID_KEY (or GLM5_KEY / QUBRID_API_KEY) in run_tasks/.env for provider=kimi-k2.6" >&2
        return 1
      fi
      ;;
    *)
      return 2
      ;;
  esac

  if [[ -z "${OPENAI_API_KEY:-}" ]]; then
    echo "Missing API key for provider=$provider" >&2
    return 1
  fi
  return 0
}

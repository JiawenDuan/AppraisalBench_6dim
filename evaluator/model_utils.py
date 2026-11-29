"""
Call evaluator model (e.g. vLLM / OpenAI-compatible API). Returns raw response string.
"""
from __future__ import annotations

import os
import time
import unicodedata
from dataclasses import dataclass
from typing import Any

from openai import APIConnectionError, APIError, OpenAI

try:
    from openai import APITimeoutError, RateLimitError
except ImportError:  # pragma: no cover
    APITimeoutError = type(None)  # type: ignore[misc, assignment]
    RateLimitError = type(None)  # type: ignore[misc, assignment]

# Total attempts = api_retries (default 2 => one retry after failure).
DEFAULT_EVAL_API_RETRIES = 2


@dataclass(frozen=True)
class EvaluatorResult:
    """Final model answer from message.content (after reasoning, if any)."""

    text: str


class EvaluatorResponseError(RuntimeError):
    """Malformed or empty response from an OpenAI-compatible evaluator API."""


EVAL_API_RETRY_CLASSES: tuple[type[BaseException], ...] = (
    APIConnectionError,
    APIError,
    EvaluatorResponseError,
)
if isinstance(APITimeoutError, type) and issubclass(APITimeoutError, BaseException):
    EVAL_API_RETRY_CLASSES = EVAL_API_RETRY_CLASSES + (APITimeoutError,)
if isinstance(RateLimitError, type) and issubclass(RateLimitError, BaseException):
    EVAL_API_RETRY_CLASSES = EVAL_API_RETRY_CLASSES + (RateLimitError,)

_THINK_START = "<" + "think" + ">"
_THINK_END = "<" + "/" + "think" + ">"


def eval_enable_thinking() -> bool:
    """True when EVAL_ENABLE_THINKING or QWEN_ENABLE_THINKING is set to 1/true/yes."""
    for key in ("EVAL_ENABLE_THINKING", "QWEN_ENABLE_THINKING"):
        raw = os.environ.get(key, "").strip().lower()
        if raw in ("1", "true", "yes", "on"):
            return True
        if raw in ("0", "false", "no", "off"):
            return False
    return False


def eval_thinking_extra_body() -> dict[str, Any]:
    """Request kwargs for Qwen/DashScope hybrid thinking mode (eval still uses content only)."""
    if not eval_enable_thinking():
        return {}
    return {
        "enable_thinking": True,
        "chat_template_kwargs": {"enable_thinking": True},
    }


def strip_embedded_thinking(text: str) -> str:
    """Keep only the post- answer when thinking tags are embedded in content."""
    if _THINK_END in text:
        return text.split(_THINK_END, 1)[-1].strip()
    if text.startswith(_THINK_START):
        return ""
    return text.strip()


def message_to_evaluator_result(message: Any) -> EvaluatorResult:
    # Prefer message.content (final answer). reasoning_content is intentionally ignored.
    content = unicodedata.normalize("NFKC", (message.content or "").strip())
    content = strip_embedded_thinking(content)
    return EvaluatorResult(text=content)


def call_evaluator(
    prompt: str,
    model: str,
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    temperature: float = 0.0,
    max_tokens: int | None = 512,
    **kwargs,
) -> EvaluatorResult:
    """
    Send prompt to the evaluator model (OpenAI-compatible, e.g. vLLM).

    Returns EvaluatorResult where `.text` is the model's final answer (message.content only).
    Reasoning tokens are never stored or used for parsing.
    """
    if base_url is not None and not str(base_url).strip():
        base_url = None
    base_url = (
        base_url
        or os.environ.get("OPENAI_BASE_URL")
        or os.environ.get("VLLM_BASE_URL")
    )
    if not base_url:
        raise ValueError(
            "Missing evaluator base URL. Set OPENAI_BASE_URL/VLLM_BASE_URL "
            "or pass --vllm_endpoint from your run script."
        )
    # vLLM's OpenAI-compatible server often uses "EMPTY" as a placeholder API key.
    # If the server is started with --api-key, the client must send a matching key.
    api_key = (
        api_key
        or os.environ.get("VLLM_API_KEY")
        or os.environ.get("OPENAI_API_KEY")
        or "EMPTY"
    )
    client = OpenAI(api_key=api_key, base_url=base_url, timeout=60.0)
    create_kwargs: dict = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": temperature,
    }
    if max_tokens is not None:
        use_mct = os.environ.get("OPENAI_USE_MAX_COMPLETION_TOKENS", "").lower() in (
            "1",
            "true",
            "yes",
        )
        if use_mct:
            create_kwargs["max_completion_tokens"] = max_tokens
        else:
            create_kwargs["max_tokens"] = max_tokens
    thinking_body = eval_thinking_extra_body()
    if thinking_body:
        caller_extra = kwargs.pop("extra_body", None) or {}
        if isinstance(caller_extra, dict):
            merged = {**thinking_body, **caller_extra}
            chat_kwargs = merged.get("chat_template_kwargs")
            if isinstance(chat_kwargs, dict) and isinstance(
                thinking_body.get("chat_template_kwargs"), dict
            ):
                merged["chat_template_kwargs"] = {
                    **thinking_body["chat_template_kwargs"],
                    **chat_kwargs,
                }
            kwargs["extra_body"] = merged
        else:
            kwargs["extra_body"] = thinking_body
    resp = client.chat.completions.create(**create_kwargs, **kwargs)
    if resp is None:
        raise EvaluatorResponseError("API returned None")
    choices = getattr(resp, "choices", None)
    if not choices:
        raise EvaluatorResponseError("API returned no choices")
    message = getattr(choices[0], "message", None)
    if message is None:
        raise EvaluatorResponseError("API returned no message")
    return message_to_evaluator_result(message)


def default_eval_api_retries() -> int:
    raw = os.environ.get("EVAL_API_RETRIES", "").strip()
    if raw:
        return max(1, int(raw))
    return DEFAULT_EVAL_API_RETRIES


def default_eval_mcqa_max_tokens() -> int:
    raw = os.environ.get("EVAL_MCQA_MAX_TOKENS", "").strip()
    if raw:
        return max(1, int(raw))
    # Reasoning models (e.g. deepseek-v4-pro) may consume the budget in reasoning_content
    # and leave message.content empty when this is too small.
    return 8192


def call_evaluator_with_retries(
    prompt: str,
    model: str,
    *,
    base_url: str | None = None,
    api_key: str | None = None,
    api_retries: int | None = None,
    temperature: float = 0.0,
    max_tokens: int | None = 512,
    on_retry: Any = None,
    **kwargs: Any,
) -> EvaluatorResult:
    """Call evaluator up to api_retries times (default 2 = initial + one retry)."""
    n = max(1, api_retries if api_retries is not None else default_eval_api_retries())
    last_exc: BaseException | None = None
    for attempt in range(n):
        try:
            return call_evaluator(
                prompt,
                model,
                base_url=base_url,
                api_key=api_key,
                temperature=temperature,
                max_tokens=max_tokens,
                **kwargs,
            )
        except ValueError:
            raise
        except EVAL_API_RETRY_CLASSES as exc:
            last_exc = exc
            if on_retry is not None:
                on_retry(attempt + 1, n, exc)
            if attempt + 1 < n:
                time.sleep(min(8.0, 0.5 * (2**attempt)))
    assert last_exc is not None
    raise last_exc

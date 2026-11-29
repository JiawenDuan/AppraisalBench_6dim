#!/usr/bin/env python3
"""Label how likely each atypical scenario expresses its target emotion via an LLM."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import sys
import threading
import time
from pathlib import Path
from typing import Any

from openai import APIConnectionError, APIError, OpenAI, RateLimitError

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_INPUT = REPO_ROOT / "atypical_appraisal_experiment" / "combined_scenarios.jsonl"
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "target_emotion_likelihood_deepseek-chat.jsonl"
DIM_ORDER = (
    "attention",
    "certainty",
    "effort",
    "pleasantness",
    "responsibility_control",
    "circumstance",
)
LABELS = ("Very possible", "Somewhat likely", "Impossible")

_thread_local = threading.local()
_write_lock = threading.Lock()


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at {path}:{line_no}: {exc}") from exc
    return rows


def existing_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    ids: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            record = json.loads(line)
        except json.JSONDecodeError:
            continue
        if record.get("status") == "error":
            continue
        sample_id = record.get("id") or record.get("sample_id")
        if sample_id:
            ids.add(str(sample_id))
    return ids


def get_thread_client(api_key: str, base_url: str) -> OpenAI:
    client = getattr(_thread_local, "client", None)
    if client is None:
        client = OpenAI(api_key=api_key, base_url=base_url, timeout=120.0)
        _thread_local.client = client
    return client


def appraisal_descriptions(record: dict[str, Any]) -> str:
    appraisals = record.get("appraisals")
    if not isinstance(appraisals, dict):
        raise ValueError(f"{record.get('id', '<missing id>')} has no appraisals object")
    blocks: list[str] = []
    for dim in DIM_ORDER:
        item = appraisals.get(dim)
        if not isinstance(item, dict):
            continue
        details: list[str] = []
        scenario_expansion = str(item.get("scenario_expansion") or "").strip()
        appraisal_expansion = str(item.get("appraisal_expansion") or "").strip()
        if scenario_expansion:
            details.append(f"Scenario expansion: {scenario_expansion}")
        if appraisal_expansion:
            details.append(f"Appraisal expansion: {appraisal_expansion}")
        if details:
            blocks.append(f"{dim}:\n" + "\n".join(details))
    return "\n\n".join(blocks)


def build_prompt(record: dict[str, Any]) -> str:
    target_emotion = str(record["emotion"]).strip()
    scenario = str(record.get("scenario") or "").strip()
    descriptions = appraisal_descriptions(record)
    if not scenario and not descriptions:
        raise ValueError(f"{record.get('id', '<missing id>')} has no scenario or appraisal expansions")
    scenario_block = scenario if scenario else "(No integrated scenario text; use only the expansions below.)"
    return f"""You are very sensitive to emotions and cognitive interpretations.

You will be given only:
- an expanded scenario
- scenario expansions and appraisal expansions for the experiencer's cognitive interpretations

Do not use any hidden metadata or original source emotion. Judge only from the information below.

Question: How possible is it that the experiencer feels {target_emotion} toward this event?

Use exactly one of these labels:
- Very possible: the scenario and cognitive interpretations strongly support {target_emotion}.
- Somewhat likely: {target_emotion} is plausible, but the support is partial, mixed, or another emotion may fit better.
- Impossible: the scenario and cognitive interpretations do not support {target_emotion}, or they strongly support a different emotion.

Expanded scenario:
{scenario_block}

Appraisal descriptions and event details:
{descriptions}

Respond as a JSON object with exactly these keys:
{{
  "label": "Very possible" | "Somewhat likely" | "Impossible",
  "reason": "one concise sentence"
}}"""


def parse_response(text: str) -> tuple[str, str]:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        data = None
    if isinstance(data, dict):
        label = str(data.get("label") or "").strip()
        reason = str(data.get("reason") or "").strip()
        for allowed in LABELS:
            if label.lower() == allowed.lower():
                return allowed, reason
    for allowed in LABELS:
        if re.search(rf"\b{re.escape(allowed)}\b", cleaned, flags=re.IGNORECASE):
            return allowed, cleaned
    raise ValueError(f"Could not parse label from response: {text!r}")


def call_one(
    record: dict[str, Any],
    *,
    api_key: str,
    base_url: str,
    model: str,
    temperature: float,
    max_retries: int,
    retry_sleep: float,
) -> dict[str, Any]:
    client = get_thread_client(api_key, base_url)
    prompt = build_prompt(record)
    last_err: BaseException | None = None
    for attempt in range(max_retries):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperature,
                max_tokens=256,
            )
            raw = resp.choices[0].message.content or ""
            label, reason = parse_response(raw)
            return {
                "id": record["id"],
                "target_emotion": record["emotion"],
                "model": model,
                "label": label,
                "reason": reason,
                "raw_response": raw.strip(),
            }
        except (RateLimitError, APIConnectionError, APIError, ValueError) as exc:
            last_err = exc
            if isinstance(exc, APIError) and getattr(exc, "status_code", None) in (400, 401, 403):
                raise
            time.sleep(retry_sleep * (attempt + 1))
    raise RuntimeError(f"Failed after {max_retries} attempts for {record.get('id')}: {last_err}")


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    with _write_lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def resolve_api_settings(provider: str, *, model_override: str | None) -> tuple[str, str, str]:
    if provider == "deepseek":
        api_key = os.environ.get("DEEPSEEK_API_KEY") or ""
        base_url = (os.environ.get("DEEPSEEK_BASE_URL") or "https://api.deepseek.com/v1").rstrip("/")
        model = model_override or os.environ.get("DEEPSEEK_MODEL") or "deepseek-chat"
        if not api_key:
            raise RuntimeError("DEEPSEEK_API_KEY missing. Set it in run_tasks/.env for provider=deepseek.")
        return api_key, base_url, model
    if provider == "openai":
        api_key = os.environ.get("OPENAI_API_KEY") or ""
        base_url = (os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        model = model_override or os.environ.get("OPENAI_MODEL") or "gpt-4o"
        if not api_key:
            raise RuntimeError("OPENAI_API_KEY missing. Set it in run_tasks/.env for provider=openai.")
        return api_key, base_url, model
    raise ValueError(f"Unknown provider: {provider!r}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--env-file", type=Path, default=REPO_ROOT / "run_tasks" / ".env")
    parser.add_argument("--provider", choices=("deepseek", "openai"), default="deepseek")
    parser.add_argument("--model", default=None)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--fresh", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_env_file(args.env_file)
    api_key, base_url, model = resolve_api_settings(args.provider, model_override=args.model)

    rows = read_jsonl(args.input)
    if args.fresh and args.output.exists():
        args.output.write_text("", encoding="utf-8")

    done = existing_ids(args.output)
    tasks = [row for row in rows if str(row.get("id")) not in done]
    if args.limit > 0:
        tasks = tasks[: args.limit]

    print(
        f"input={args.input} total={len(rows)} new_calls={len(tasks)} "
        f"provider={args.provider} model={model} workers={args.workers}",
        flush=True,
    )
    if not tasks:
        return

    completed = 0
    failed = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
        futures = {
            executor.submit(
                call_one,
                record,
                api_key=api_key,
                base_url=base_url,
                model=model,
                temperature=args.temperature,
                max_retries=5,
                retry_sleep=2.0,
            ): record
            for record in tasks
        }
        for future in as_completed(futures):
            record = futures[future]
            try:
                result = future.result()
            except Exception as exc:  # noqa: BLE001
                failed += 1
                append_jsonl(
                    args.output,
                    {
                        "id": record.get("id"),
                        "target_emotion": record.get("emotion"),
                        "model": model,
                        "status": "error",
                        "error": repr(exc),
                    },
                )
                print(f"[error] {record.get('id')}: {exc!r}", flush=True)
                continue
            append_jsonl(args.output, result)
            completed += 1
            if completed % 25 == 0 or completed == len(tasks):
                print(f"progress completed={completed}/{len(tasks)} failed={failed}", flush=True)

    print(f"done completed={completed} failed={failed} output={args.output}", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

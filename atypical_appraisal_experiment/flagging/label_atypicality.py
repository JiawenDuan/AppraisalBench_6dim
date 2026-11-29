#!/usr/bin/env python3
"""Label how counterintuitive an atypical scenario is relative to its source emotion."""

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
DEFAULT_INPUT = (
    REPO_ROOT / "atypical_appraisal_experiment" / "debug" / "debug_scenarios" / "stratified_16_regen" / "combined_scenarios.jsonl"
)
DEFAULT_OUTPUT = Path(__file__).resolve().parent / "atypicality_gpt-4o.jsonl"
DIM_ORDER = (
    "attention",
    "certainty",
    "effort",
    "pleasantness",
    "responsibility_control",
    "circumstance",
)
LABELS = ("Strong", "Moderate", "Weak")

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


def converted_appraisal_block(record: dict[str, Any]) -> str:
    converted = record.get("converted_appraisal_values") or {}
    if not isinstance(converted, dict) or not converted:
        return "(No converted dimensions recorded.)"

    appraisals = record.get("appraisals")
    if not isinstance(appraisals, dict):
        return "(No appraisals object.)"

    blocks: list[str] = []
    for dim in DIM_ORDER:
        if dim not in converted:
            continue
        item = appraisals.get(dim)
        if not isinstance(item, dict):
            continue
        details: list[str] = [f"converted value: {converted[dim]}"]
        scenario_expansion = str(item.get("scenario_expansion") or "").strip()
        appraisal_expansion = str(item.get("appraisal_expansion") or "").strip()
        if scenario_expansion:
            details.append(f"Scenario expansion: {scenario_expansion}")
        if appraisal_expansion:
            details.append(f"Appraisal expansion: {appraisal_expansion}")
        blocks.append(f"{dim}:\n" + "\n".join(details))
    return "\n\n".join(blocks) if blocks else "(Converted dims listed but expansions missing.)"


def build_prompt(record: dict[str, Any]) -> str:
    seed_event = str(record.get("seed_event") or "").strip()
    source_emotion = str(record.get("source_emotion") or "").strip()
    target_emotion = str(record.get("emotion") or "").strip()
    scenario = str(record.get("scenario") or "").strip()
    converted_block = converted_appraisal_block(record)
    converted_summary = json.dumps(record.get("converted_appraisal_values") or {}, ensure_ascii=False)

    scenario_block = scenario if scenario else "(No integrated scenario text.)"
    return f"""You judge ATYPICALITY for appraisal-based emotion research.

Setup:
- Seed event (what happened): {seed_event}
- Typical emotion most people would expect from the event alone: {source_emotion}
- This person's target emotion (from their appraisals): {target_emotion}
- Converted appraisal dimensions (flipped from typical): {converted_summary}

Question: How counterintuitive is this person's emotional path relative to the typical reading?

Use exactly one label:
- Strong: the seed still clearly suggests {source_emotion}, but the converted cognitive
  interpretations are visibly different from the default AND coherently support {target_emotion}.
  A reader can see "same event, unusual reading."
- Moderate: some contrast is present, but the converted interpretations partly overlap the
  typical reading or the target still feels like a nearby/alternative normal reaction.
- Weak: the expansions read like the typical {source_emotion} path, or the flip is not
  visible; target emotion would surprise a reader without clear appraisal justification.

Integrated scenario (neutral facts; optional context):
{scenario_block}

Converted-dimension expansions (primary evidence):
{converted_block}

Respond as JSON only:
{{
  "label": "Strong" | "Moderate" | "Weak",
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
                "source_emotion": record.get("source_emotion"),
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
    parser.add_argument("--provider", choices=("deepseek", "openai"), default="openai")
    parser.add_argument("--model", default=None)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--temperature", type=float, default=0.0)
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument(
        "--reject-weak",
        action="store_true",
        help="Exit 1 if any labeled Weak (for CI gates).",
    )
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
        if args.reject_weak and args.output.exists():
            weak = [
                json.loads(line)["id"]
                for line in args.output.read_text(encoding="utf-8").splitlines()
                if line.strip()
                and json.loads(line).get("label") == "Weak"
                and json.loads(line).get("status") != "error"
            ]
            if weak:
                print(f"reject-weak: {weak}", flush=True)
                raise SystemExit(1)
        return

    completed = 0
    failed = 0
    weak_ids: list[str] = []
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
            if result.get("label") == "Weak":
                weak_ids.append(str(result.get("id")))
            completed += 1
            print(f"[ok] {result.get('id')} -> {result.get('label')} ({completed}/{len(tasks)})", flush=True)

    print(f"done completed={completed} failed={failed} output={args.output}", flush=True)
    if weak_ids:
        print(f"weak_count={len(weak_ids)} ids={weak_ids}", flush=True)
    if failed:
        raise SystemExit(1)
    if args.reject_weak and weak_ids:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

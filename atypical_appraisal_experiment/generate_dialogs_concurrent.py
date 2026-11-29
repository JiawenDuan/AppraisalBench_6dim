#!/usr/bin/env python3
"""Generate Experiencer-Responder dialogs from atypical scenarios concurrently."""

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

from openai import OpenAI

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
INTERACTION_DIR = REPO_ROOT / "interaction"
if str(INTERACTION_DIR) not in sys.path:
    sys.path.insert(0, str(INTERACTION_DIR))
SEED2SCENARIO_DIR = REPO_ROOT / "seed2scenario"
if str(SEED2SCENARIO_DIR) not in sys.path:
    sys.path.insert(0, str(SEED2SCENARIO_DIR))

import run_seed2scenario as rs  # noqa: E402
from utils.make_prompt import (  # noqa: E402
    prompt_advanced_assistant,
    prompt_assistant,
    prompt_atypical_user,
)


DEFAULT_SCENARIO_FILE = REPO_ROOT / "atypical_appraisal_framing" / "combined_scenarios.jsonl"
DEFAULT_OUTPUT_FILE = (
    REPO_ROOT / "atypical_appraisal_framing" / "output" / "selected_16_gpt4o_dialogs" / "dialog.jsonl"
)
DEFAULT_LOG_FILE = (
    REPO_ROOT
    / "atypical_appraisal_framing"
    / "output"
    / "selected_16_gpt4o_dialogs"
    / "generation_log.jsonl"
)
EXPERIENCER = "Experiencer"
RESPONDER = "Responder"
END_OF_MESSAGE = "<EOS>"


_thread_local = threading.local()
_write_lock = threading.Lock()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def get_thread_client() -> OpenAI:
    client = getattr(_thread_local, "client", None)
    if client is None:
        client = OpenAI(api_key=rs.API_KEY, base_url=rs.BASE_URL)
        _thread_local.client = client
    return client


def clean_response(text: str, agent_name: str) -> str:
    text = (text or "").strip()
    text = re.sub(r"^\s*\[.*?]:", "", text).strip()
    text = re.sub(rf"^\s*{re.escape(agent_name)}\s*:", "", text).strip()
    text = re.sub(rf"{re.escape(END_OF_MESSAGE)}$", "", text).strip()
    if END_OF_MESSAGE in text:
        text = text.split(END_OF_MESSAGE)[0].strip()
    return text


def build_messages(agent_name: str, role_desc: str, conversation: list[dict[str, str]]) -> list[dict[str, str]]:
    messages: list[dict[str, str]] = [{"role": "system", "content": role_desc.strip()}]
    for turn in conversation:
        for speaker, content in turn.items():
            if speaker == agent_name:
                messages.append({"role": "assistant", "content": f"{content}{END_OF_MESSAGE}"})
            else:
                messages.append({"role": "user", "content": f"[{speaker}]: {content}{END_OF_MESSAGE}"})
    messages.append({"role": "user", "content": f"Now you speak, {agent_name}.{END_OF_MESSAGE}"})
    return messages


def call_chat(
    client: OpenAI,
    agent_name: str,
    role_desc: str,
    conversation: list[dict[str, str]],
    *,
    model: str,
    temperature: float,
    max_tokens: int,
) -> str:
    kwargs: dict[str, Any] = {
        "model": model,
        "messages": build_messages(agent_name, role_desc, conversation),
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    try:
        completion = client.chat.completions.create(**kwargs)
    except Exception as exc:  # noqa: BLE001
        msg = str(exc)
        if "max_completion_tokens" in msg and "max_tokens" in msg:
            kwargs.pop("max_tokens", None)
            kwargs["max_completion_tokens"] = max_tokens
            completion = client.chat.completions.create(**kwargs)
        else:
            raise
    return clean_response(completion.choices[0].message.content or "", agent_name)


def generate_dialog(task: dict[str, Any]) -> dict[str, Any]:
    scenario = task["scenario"]
    client = get_thread_client()
    user_desc = prompt_atypical_user(scenario, template_path=task["user_prompt"])
    assistant_prompt_path = Path(task["assistant_prompt"])
    if assistant_prompt_path.name == "atypical_responder.txt":
        assistant_desc = prompt_advanced_assistant(scenario, template_path=assistant_prompt_path)
    else:
        assistant_desc = prompt_assistant(template_path=assistant_prompt_path)
    conversation: list[dict[str, str]] = []
    responder_first = bool(task.get("responder_first"))

    for _ in range(task["max_rounds"]):
        if responder_first:
            responder_text = call_chat(
                client,
                RESPONDER,
                assistant_desc,
                conversation,
                model=task["model"],
                temperature=task["temperature"],
                max_tokens=task["max_tokens"],
            )
            conversation.append({RESPONDER: responder_text})
            experiencer_text = call_chat(
                client,
                EXPERIENCER,
                user_desc,
                conversation,
                model=task["model"],
                temperature=task["temperature"],
                max_tokens=task["max_tokens"],
            )
            conversation.append({EXPERIENCER: experiencer_text})
        else:
            experiencer_text = call_chat(
                client,
                EXPERIENCER,
                user_desc,
                conversation,
                model=task["model"],
                temperature=task["temperature"],
                max_tokens=task["max_tokens"],
            )
            conversation.append({EXPERIENCER: experiencer_text})
            responder_text = call_chat(
                client,
                RESPONDER,
                assistant_desc,
                conversation,
                model=task["model"],
                temperature=task["temperature"],
                max_tokens=task["max_tokens"],
            )
            conversation.append({RESPONDER: responder_text})

    return {
        "scenario_id": scenario.get("id", ""),
        "emotion": scenario.get("emotion", ""),
        "conversation": conversation,
    }


def existing_scenario_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    ids = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        sid = row.get("scenario_id")
        if sid:
            ids.add(str(sid))
    return ids


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--scenario-file", type=Path, default=DEFAULT_SCENARIO_FILE)
    parser.add_argument("--output-file", type=Path, default=DEFAULT_OUTPUT_FILE)
    parser.add_argument("--log-file", type=Path, default=DEFAULT_LOG_FILE)
    parser.add_argument("--provider", choices=("openai", "bailian", "auto"), default="openai")
    parser.add_argument("--model", default="gpt-4o")
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--max-rounds", type=int, default=3)
    parser.add_argument("--max-tokens", type=int, default=500)
    parser.add_argument("--temperature", type=float, default=0.7)
    parser.add_argument("--max-retries", type=int, default=2)
    parser.add_argument("--retry-sleep", type=float, default=2.0)
    parser.add_argument(
        "--user-prompt",
        type=Path,
        default=REPO_ROOT / "interaction" / "prompt" / "atypical_experiencer.txt",
    )
    parser.add_argument(
        "--assistant-prompt",
        type=Path,
        default=REPO_ROOT / "interaction" / "prompt" / "atypical_responder.txt",
    )
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument(
        "--responder-first",
        action="store_true",
        help="Responder opens with the seed event, then alternates Experiencer/Responder per round.",
    )
    args = parser.parse_args()

    for attr in ("scenario_file", "output_file", "log_file", "user_prompt", "assistant_prompt"):
        value = getattr(args, attr)
        if not value.is_absolute():
            setattr(args, attr, REPO_ROOT / value)

    if args.model:
        os.environ["SEED2SCENARIO_MODEL"] = args.model
    rs.API_KEY, rs.BASE_URL, rs.MODEL, rs.REASONING_EFFORT, rs.ENABLE_THINKING = rs.resolve_api_settings(
        args.provider
    )

    scenarios = read_jsonl(args.scenario_file)
    args.output_file.parent.mkdir(parents=True, exist_ok=True)
    args.log_file.parent.mkdir(parents=True, exist_ok=True)
    if args.fresh:
        args.output_file.write_text("", encoding="utf-8")
        args.log_file.write_text("", encoding="utf-8")
        done_ids: set[str] = set()
    else:
        args.output_file.touch()
        args.log_file.touch()
        done_ids = existing_scenario_ids(args.output_file)

    tasks = [
        {
            "scenario": scenario,
            "model": rs.MODEL,
            "max_rounds": args.max_rounds,
            "max_tokens": args.max_tokens,
            "temperature": args.temperature,
            "user_prompt": args.user_prompt,
            "assistant_prompt": args.assistant_prompt,
            "responder_first": args.responder_first,
            "max_retries": args.max_retries,
            "retry_sleep": args.retry_sleep,
        }
        for scenario in scenarios
        if str(scenario.get("id", "")) not in done_ids
    ]
    print(
        f"scenarios={len(scenarios)} tasks={len(tasks)} workers={args.workers} output={args.output_file}",
        flush=True,
    )

    completed = 0
    failed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_task = {executor.submit(generate_dialog, task): task for task in tasks}
        for future in as_completed(future_to_task):
            task = future_to_task[future]
            scenario_id = task["scenario"].get("id", "")
            try:
                record = future.result()
            except Exception as exc:  # noqa: BLE001
                failed += 1
                with _write_lock:
                    append_jsonl(
                        args.log_file,
                        {"status": "error", "scenario_id": scenario_id, "error": repr(exc)},
                    )
                print(f"[error] {scenario_id}: {exc!r}", flush=True)
                continue
            with _write_lock:
                append_jsonl(args.output_file, record)
                append_jsonl(args.log_file, {"status": "ok", "scenario_id": scenario_id})
            completed += 1
            if completed % 10 == 0 or completed == len(tasks):
                print(f"progress completed={completed}/{len(tasks)} failed={failed}", flush=True)

    print(f"done completed={completed} failed={failed}", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

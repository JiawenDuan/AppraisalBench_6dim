#!/usr/bin/env python3
"""Append missing Task2/Task4 question rows using GPT-4o-generated distractors."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import random
import sys
import threading
from pathlib import Path
from typing import Any

from openai import APIError

REPO_ROOT = Path(__file__).resolve().parents[1]
EVALUATOR_DIR = REPO_ROOT / "evaluator"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(EVALUATOR_DIR) not in sys.path:
    sys.path.insert(0, str(EVALUATOR_DIR))

from run_task2_build_binary_qa import (  # noqa: E402
    DIMENSIONS,
    STATE_FN,
    build_distractor_prompt,
    distractor_values_for,
    generate_unique_distractor,
    load_prompt,
    read_jsonl,
    render_dialog,
)


DEFAULT_EXPERIMENT = REPO_ROOT / "atypical_appraisal_experiment"
DEFAULT_SCENARIOS = DEFAULT_EXPERIMENT / "combined_scenarios.jsonl"
DEFAULT_DIALOGS = DEFAULT_EXPERIMENT / "dialog" / "dialog.jsonl"
DEFAULT_OUTPUT_DIR = DEFAULT_EXPERIMENT / "atypical_task24_question"
DEFAULT_STEMS = DEFAULT_EXPERIMENT / "task2_4_question_stem.json"
DEFAULT_PROMPT = REPO_ROOT / "evaluator" / "prompt" / "task2" / "generate_distractor_appraisal_expansion.txt"
DEFAULT_REPORT = DEFAULT_OUTPUT_DIR / "missing_ids_report_gpt4o.json"
DEFAULT_ERROR_LOG = DEFAULT_OUTPUT_DIR / "missing_generation_gpt4o_errors.jsonl"


_write_locks = {dim: threading.Lock() for dim in DIMENSIONS}
_error_lock = threading.Lock()


def parse_allowed_values(raw: str) -> frozenset[int] | None:
    text = (raw or "").strip()
    if not text:
        return None
    return frozenset(int(part.strip()) for part in text.split(",") if part.strip())


def dims_for_scenario(scenario: dict[str, Any], allowed_values: frozenset[int] | None) -> list[str]:
    """Return dimension keys to questionize; filter by appraisal value when set."""
    appraisals = scenario.get("appraisals") or {}
    out: list[str] = []
    for dim in DIMENSIONS:
        block = appraisals.get(dim)
        if not isinstance(block, dict):
            continue
        value = int(block.get("value", -1))
        if allowed_values is not None and value not in allowed_values:
            continue
        out.append(dim)
    return out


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


def existing_ids(output_dir: Path, dim: str) -> set[str]:
    path = output_dir / f"{dim}.jsonl"
    if not path.exists():
        return set()
    ids: set[str] = set()
    for row in read_jsonl(path):
        sid = row.get("scenario_id")
        if sid:
            ids.add(str(sid))
    return ids


def append_jsonl(path: Path, record: dict[str, Any], lock: threading.Lock) -> None:
    with lock:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def build_question_record(
    *,
    scenario_row: dict[str, Any],
    dim: str,
    dialog_by_id: dict[str, dict[str, Any]],
    stems: dict[str, str],
    prompt_template: str,
    model: str,
    base_url: str | None,
    api_key: str | None,
    retries: int,
    retry_sleep: float,
    seed: int,
) -> dict[str, Any]:
    scenario_id = scenario_row["id"]
    dialog_rec = dialog_by_id.get(scenario_id)
    if dialog_rec is None:
        raise ValueError(f"Missing dialog for scenario_id={scenario_id}")

    scenario_text = scenario_row.get("scenario", "")
    emotion = scenario_row.get("emotion", "")
    appraisals = scenario_row.get("appraisals") or {}
    if dim not in appraisals:
        raise KeyError(f"Missing appraisals[{dim!r}] for scenario_id={scenario_id}")

    app = appraisals[dim]
    correct_value = int(app["value"])
    correct_answer = (app.get("appraisal_expansion") or "").strip()
    if not correct_answer:
        raise ValueError(f"Missing correct appraisal_expansion: {scenario_id}/{dim}")

    distractor_values = distractor_values_for(correct_value)
    distractor_answers: list[str] = []
    for value in distractor_values:
        target_state = STATE_FN[dim](value)
        prompt = build_distractor_prompt(
            prompt_template,
            scenario=scenario_text,
            dim=dim,
            target_state=target_state,
        )
        distractor = generate_unique_distractor(
            prompt=prompt,
            model=model,
            base_url=base_url,
            api_key=api_key,
            retries=retries,
            sleep_sec=retry_sleep,
            existing_answers=[correct_answer] + distractor_answers,
        )
        distractor_answers.append(distractor)

    options = [correct_answer] + distractor_answers
    rng = random.Random(f"{seed}:{scenario_id}:{dim}:gpt4o")
    rng.shuffle(options)
    option_map = {"A": options[0], "B": options[1], "C": options[2], "D": options[3]}
    correct_option = next(key for key, value in option_map.items() if value == correct_answer)

    return {
        "scenario_id": scenario_id,
        "appraisal_dimension": dim,
        "question_stem": stems[dim],
        "scenario": scenario_text,
        "dialog": render_dialog(dialog_rec.get("conversation", [])),
        "emotion": emotion,
        "option_A": option_map["A"],
        "option_B": option_map["B"],
        "option_C": option_map["C"],
        "option_D": option_map["D"],
        "correct_option": correct_option,
        "correct_value": correct_value,
        "distractor_values": distractor_values,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    parser.add_argument("--dialogs", type=Path, default=DEFAULT_DIALOGS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT_DIR)
    parser.add_argument("--question-stems", type=Path, default=DEFAULT_STEMS)
    parser.add_argument("--prompt", type=Path, default=DEFAULT_PROMPT)
    parser.add_argument("--env-file", type=Path, default=REPO_ROOT / "run_tasks" / ".env")
    parser.add_argument("--missing-report", type=Path, default=DEFAULT_REPORT)
    parser.add_argument("--error-log", type=Path, default=DEFAULT_ERROR_LOG)
    parser.add_argument("--model", type=str, default="gpt-4o")
    parser.add_argument("--base-url", type=str, default=None)
    parser.add_argument("--api-key", type=str, default=None)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--retries", type=int, default=2, help="API attempts per distractor (2 = one retry).")
    parser.add_argument("--retry-sleep", type=float, default=1.5)
    parser.add_argument("--limit", type=int, default=0, help="Debug limit over missing task rows.")
    parser.add_argument(
        "--values",
        default="",
        help="Comma-separated appraisal values to include (e.g. 0,3). Default: all values.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_env_file(args.env_file)

    base_url = args.base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1"
    api_key = args.api_key or os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit("OPENAI_API_KEY missing after loading --env-file")

    scenarios = read_jsonl(args.scenarios)
    dialogs = read_jsonl(args.dialogs)
    stems = json.loads(args.question_stems.read_text(encoding="utf-8"))
    prompt_template = load_prompt(args.prompt)
    dialog_by_id = {row.get("scenario_id"): row for row in dialogs if row.get("scenario_id")}
    allowed_values = parse_allowed_values(args.values)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    existing_by_dim = {dim: existing_ids(args.output_dir, dim) for dim in DIMENSIONS}
    tasks: list[tuple[dict[str, Any], str]] = []
    missing_by_dim: dict[str, list[str]] = {dim: [] for dim in DIMENSIONS}
    for scenario in scenarios:
        sid = scenario["id"]
        for dim in dims_for_scenario(scenario, allowed_values):
            if sid not in existing_by_dim[dim]:
                tasks.append((scenario, dim))
                missing_by_dim[dim].append(sid)
    if args.limit > 0:
        tasks = tasks[: args.limit]

    report = {
        "model": args.model,
        "base_url": base_url,
        "allowed_values": sorted(allowed_values) if allowed_values is not None else "all",
        "combined_count": len(scenarios),
        "missing_task_count": len(tasks),
        "missing_by_dim_counts": {dim: len(ids) for dim, ids in missing_by_dim.items()},
        "missing_by_dim": missing_by_dim,
    }
    args.missing_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    values_note = "all" if allowed_values is None else ",".join(str(v) for v in sorted(allowed_values))
    print(
        f"combined={len(scenarios)} missing_task_rows={len(tasks)} values={values_note} "
        f"model={args.model} workers={args.workers} output_dir={args.output_dir}",
        flush=True,
    )
    if not tasks:
        return

    # Avoid mixing errors from older runs with this run.
    if args.error_log.exists():
        args.error_log.unlink()

    def run_one(task: tuple[dict[str, Any], str]) -> tuple[str, dict[str, Any]]:
        scenario, dim = task
        record = build_question_record(
            scenario_row=scenario,
            dim=dim,
            dialog_by_id=dialog_by_id,
            stems=stems,
            prompt_template=prompt_template,
            model=args.model,
            base_url=base_url,
            api_key=api_key,
            retries=args.retries,
            retry_sleep=args.retry_sleep,
            seed=args.seed,
        )
        return dim, record

    completed = 0
    failed = 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
        future_to_task = {executor.submit(run_one, task): task for task in tasks}
        for future in as_completed(future_to_task):
            scenario, dim = future_to_task[future]
            try:
                out_dim, record = future.result()
            except Exception as exc:  # noqa: BLE001
                failed += 1
                append_jsonl(
                    args.error_log,
                    {
                        "scenario_id": scenario.get("id"),
                        "appraisal_dimension": dim,
                        "error": repr(exc),
                    },
                    _error_lock,
                )
                if isinstance(exc, APIError) and getattr(exc, "status_code", None) in (401, 403):
                    print(f"[fatal] {scenario.get('id')}/{dim}: {exc!r}", flush=True)
                    raise SystemExit(1) from exc
                print(f"[error] {scenario.get('id')}/{dim}: {exc!r}", flush=True)
                continue

            append_jsonl(args.output_dir / f"{out_dim}.jsonl", record, _write_locks[out_dim])
            completed += 1
            if completed % 25 == 0 or completed + failed == len(tasks):
                print(f"progress completed={completed}/{len(tasks)} failed={failed}", flush=True)

    print(f"done completed={completed} failed={failed}", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

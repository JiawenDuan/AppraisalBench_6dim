#!/usr/bin/env python3
"""Regenerate scenarios for the 16 stratified one-per-pair samples (new atypical prompts)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO_ROOT / "atypical_appraisal_experiment"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from generate_selected_scenarios_concurrent import (  # noqa: E402
    append_jsonl,
    existing_ids,
    generate_one,
    get_thread_client,
    read_jsonl,
)
import run_seed2scenario as rs  # noqa: E402
from appraisal_dimensions_static import DIM_ORDER  # noqa: E402

DEFAULT_INPUT = EXPERIMENT / "combined_scenarios_stratified_one_per_pair.jsonl"
DEFAULT_OUT_DIR = EXPERIMENT / "debug" / "debug_scenarios" / "stratified_16_regen"


def resolve_seed_path(source_file: str) -> Path:
    name = Path(source_file).name
    for candidate in (
        EXPERIMENT / "1d" / "seeds" / name,
        EXPERIMENT / "2d" / "seed" / name,
        REPO_ROOT / source_file,
        REPO_ROOT / source_file.replace("atypical_appraisal_framing/", "atypical_appraisal_experiment/"),
    ):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"Cannot resolve seed file from source_file={source_file!r}")


def load_stratified_tasks(input_path: Path, shared: dict[str, Any]) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    for row in read_jsonl(input_path):
        record_id = str(row.get("id", "")).strip()
        source_file = str(row.get("source_file", "")).strip()
        source_index = int(row.get("source_index", 0))
        if not record_id or not source_file:
            raise ValueError(f"Missing id/source_file in stratified row: {row}")

        seed_path = resolve_seed_path(source_file)
        seed_rows = read_jsonl(seed_path)
        if source_index < 0 or source_index >= len(seed_rows):
            raise IndexError(f"{record_id}: source_index={source_index} out of range for {seed_path}")
        seed_row = seed_rows[source_index]
        expected_id = f"{seed_row['sampleid']}__to_{str(seed_row['target emotion']).strip().lower()}"
        if expected_id != record_id:
            raise ValueError(
                f"{record_id}: seed row at index {source_index} produces id {expected_id}, not {record_id}"
            )

        tasks.append(
            {
                "category": seed_path.stem,
                "seed_file": seed_path,
                "seed_row": seed_row,
                "index": source_index,
                "expected_id": record_id,
                **shared,
            }
        )
    return tasks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--provider", choices=("openai", "bailian", "auto"), default="openai")
    parser.add_argument("--model", default="gpt-4o")
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--fresh", action="store_true")
    args = parser.parse_args()

    if not args.input.is_absolute():
        args.input = REPO_ROOT / args.input
    if not args.out_dir.is_absolute():
        args.out_dir = REPO_ROOT / args.out_dir
    args.out_dir.mkdir(parents=True, exist_ok=True)

    if args.model:
        os.environ["SEED2SCENARIO_MODEL"] = args.model
    rs.API_KEY, rs.BASE_URL, rs.MODEL, rs.REASONING_EFFORT, rs.ENABLE_THINKING = rs.resolve_api_settings(
        args.provider
    )
    get_thread_client()

    combined_path = args.out_dir / "combined_scenarios.jsonl"
    log_path = args.out_dir / "generation_log.jsonl"
    if args.fresh:
        combined_path.write_text("", encoding="utf-8")
        log_path.write_text("", encoding="utf-8")
    else:
        combined_path.touch()
        log_path.touch()

    shared = {
        "dim_static": {dim: rs.build_dim_static(dim) for dim in DIM_ORDER},
        "step1_header": rs.load_prompt("step1_shared_header"),
        "step2_header": rs.load_prompt("step2_shared_header"),
        "step3_header": rs.load_prompt("step3_scenario_summary"),
    }

    combined_done = set() if args.fresh else existing_ids(combined_path)
    tasks = load_stratified_tasks(args.input, shared)
    tasks = [t for t in tasks if t["expected_id"] not in combined_done]

    print(
        f"input={args.input} tasks={len(tasks)} workers={args.workers} out={args.out_dir}",
        flush=True,
    )
    if not tasks:
        print("Nothing to do (all ids already in combined_scenarios.jsonl).", flush=True)
        return

    completed = 0
    failed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_task = {executor.submit(generate_one, task): task for task in tasks}
        for future in as_completed(future_to_task):
            task = future_to_task[future]
            record_id = task["expected_id"]
            try:
                record = future.result()
            except Exception as exc:  # noqa: BLE001
                failed += 1
                append_jsonl(
                    log_path,
                    {"status": "error", "id": record_id, "error": repr(exc)},
                )
                print(f"[error] {record_id}: {exc!r}", flush=True)
                continue

            if record["id"] != record_id:
                failed += 1
                print(f"[error] {record_id}: produced id {record['id']}", flush=True)
                continue

            append_jsonl(combined_path, record)
            append_jsonl(log_path, {"status": "ok", "id": record_id})
            completed += 1
            print(f"[ok] {record_id} ({completed}/{len(tasks)})", flush=True)

    print(f"done completed={completed} failed={failed}", flush=True)
    print(f"output={combined_path}", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

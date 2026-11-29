#!/usr/bin/env python3
"""Generate typical seed-to-scenario outputs for the current 416-sample set.

This script uses the selected sample IDs from evaluation outputs only as the
experimental subset. For each selected ``sample_XXXX__to_...`` ID, it looks up
``sample_XXXX`` in ``output/seed2scenario/scenarios.jsonl`` and regenerates a
typical scenario using the original seed emotion and original appraisal values.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
import re
import sys
import threading
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
SEED2SCENARIO_DIR = REPO_ROOT / "seed2scenario"
if str(SEED2SCENARIO_DIR) not in sys.path:
    sys.path.insert(0, str(SEED2SCENARIO_DIR))
EVALUATOR_DIR = REPO_ROOT / "evaluator"
if str(EVALUATOR_DIR) not in sys.path:
    sys.path.insert(0, str(EVALUATOR_DIR))

import run_seed2scenario as rs  # noqa: E402
from appraisal_dimensions_static import DIM_META, DIM_ORDER  # noqa: E402
from run_task2_build_binary_qa import (  # noqa: E402
    attention_state,
    certainty_state,
    circumstance_state,
    effort_state,
    pleasantness_state,
    responsibility_control_state,
)


DEFAULT_SAMPLE_FILE = (
    REPO_ROOT / "atypical_appraisal_framing" / "evaluation" / "task1" / "gpt-4o.jsonl"
)
DEFAULT_SEED_SCENARIOS = REPO_ROOT / "output" / "seed2scenario" / "scenarios.jsonl"
DEFAULT_STAGE1_PROMPT = (
    REPO_ROOT / "atypical_appraisal_framing" / "typical_stage1_shared_header.txt"
)
DEFAULT_OUT_DIR = (
    REPO_ROOT / "atypical_appraisal_framing" / "output" / "typical_416_seed2scenario"
)

STATE_FNS = {
    "attention": attention_state,
    "certainty": certainty_state,
    "effort": effort_state,
    "pleasantness": pleasantness_state,
    "responsibility_control": responsibility_control_state,
    "circumstance": circumstance_state,
}

_thread_local = threading.local()
_write_lock = threading.Lock()


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    return rows


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    with _write_lock:
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")


def get_thread_client():
    client = getattr(_thread_local, "client", None)
    if client is None:
        client = rs.get_client()
        _thread_local.client = client
    return client


def selected_sample_ids(sample_file: Path) -> list[str]:
    ids: list[str] = []
    seen: set[str] = set()
    for row in read_jsonl(sample_file):
        sample_id = str(row.get("sample_id") or "").strip()
        if not sample_id or sample_id in seen:
            continue
        seen.add(sample_id)
        ids.append(sample_id)
    return ids


def source_sample_id(sample_id: str) -> str:
    match = re.match(r"^(sample_\d+)(?:__to_.+)?$", sample_id)
    if not match:
        raise ValueError(f"Unexpected sample_id format: {sample_id}")
    return match.group(1)


def load_seed_index(seed_scenarios: Path) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for row in read_jsonl(seed_scenarios):
        seed_id = str(row.get("id") or "").strip()
        if seed_id:
            index[seed_id] = row
    return index


def existing_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    ids: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError:
            continue
        record_id = row.get("id")
        if record_id:
            ids.add(str(record_id))
    return ids


def original_values(seed_row: dict[str, Any]) -> dict[str, int]:
    return {dim: int(seed_row["appraisals"][dim]["value"]) for dim in DIM_ORDER}


def build_dim_blocks(
    values: dict[str, int],
    dim_static: dict[str, Any],
    dims: list[str],
) -> str:
    return "\n\n".join(
        rs.build_dimension_block(
            dim_key=dim,
            state_text=STATE_FNS[dim](values[dim]),
            dim_static=dim_static[dim],
            dim_meta=DIM_META[dim],
        )
        for dim in dims
    )


def appraisal_block(dim_key: str, value: int, expansions: dict[str, dict[str, str]]) -> dict:
    ex = expansions[dim_key]
    if dim_key == "pleasantness":
        return {"value": value, "appraisal_expansion": ex["appraisal_expansion"]}
    return {
        "value": value,
        "scenario_expansion": ex.get("scenario_expansion") or "",
        "appraisal_expansion": ex.get("appraisal_expansion") or "",
    }


def output_id_for(sample_id: str, seed_id: str, id_mode: str) -> str:
    if id_mode == "source":
        return seed_id
    if id_mode == "typical_suffix":
        return f"{seed_id}__typical"
    return sample_id


def generate_one(task: dict[str, Any]) -> dict[str, Any]:
    sample_id: str = task["sample_id"]
    seed_id: str = task["seed_id"]
    seed_row: dict[str, Any] = task["seed_row"]
    dim_static: dict[str, Any] = task["dim_static"]
    step1_template: str = task["step1_template"]
    step2_header: str = task["step2_header"]
    step3_header: str = task["step3_header"]
    id_mode: str = task["id_mode"]

    client = get_thread_client()
    values = original_values(seed_row)
    seed_event = str(seed_row["seed_event"]).strip()
    typical_emotion = str(seed_row["emotion"]).strip().lower()
    anchor_dims = [dim for dim in DIM_ORDER if values[dim] in (0, 3)]
    softer_dims = [dim for dim in DIM_ORDER if values[dim] in (1, 2)]

    expansions: dict[str, dict[str, str]] = {}
    if anchor_dims:
        step1_prompt = (
            step1_template.replace("{emotion}", typical_emotion)
            .replace("{EVENT}", seed_event)
            .replace("{DIMENSION_BLOCKS}", build_dim_blocks(values, dim_static, anchor_dims))
        )
        parsed = rs.call_and_parse_with_retry(
            client=client,
            prompt=step1_prompt,
            expected_labels=rs.dual_track_expected_output_labels(anchor_dims),
            step_name=f"{sample_id} typical step1",
        )
        expansions.update(rs.merge_dual_track_parsed(anchor_dims, parsed))

    if softer_dims:
        expanded_scenario_text = rs.build_expanded_scenario_text(
            expansions, anchor_dims, seed_event
        )
        step2_prompt = step2_header.replace(
            "{EXPANDED_SCENARIO}", expanded_scenario_text
        ).replace(
            "{DIMENSION_BLOCKS}", build_dim_blocks(values, dim_static, softer_dims)
        )
        parsed = rs.call_and_parse_with_retry(
            client=client,
            prompt=step2_prompt,
            expected_labels=rs.dual_track_expected_output_labels(softer_dims),
            step_name=f"{sample_id} typical step2",
        )
        expansions.update(rs.merge_dual_track_parsed(softer_dims, parsed))

    missing = [dim for dim in DIM_ORDER if dim not in expansions]
    if missing:
        raise RuntimeError(f"Missing expansions for {sample_id}: {missing}")

    step3_prompt = rs.build_step3_scenario_summary_prompt(
        seed_event, typical_emotion, expansions, step3_header
    )
    integrated = rs.integrate_scenario_with_llm(client, step3_prompt)

    return {
        "id": output_id_for(sample_id, seed_id, id_mode),
        "requested_sample_id": sample_id,
        "source_sampleid": seed_id,
        "emotion": typical_emotion,
        "seed_event": seed_event,
        "scenario": integrated,
        "appraisals": {
            dim: appraisal_block(dim, values[dim], expansions) for dim in DIM_ORDER
        },
        "original_appraisal_values": values,
        "generation_appraisal_values": values,
        "generation_type": "typical_emotion_conditioned",
        "stage1_prompt": str(task["stage1_prompt_path"].relative_to(REPO_ROOT)),
        "seed_scenarios_file": str(task["seed_scenarios"].relative_to(REPO_ROOT)),
        "model": rs.MODEL,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Regenerate typical seed-to-scenario records for selected sample IDs."
    )
    parser.add_argument("--sample-file", type=Path, default=DEFAULT_SAMPLE_FILE)
    parser.add_argument("--seed-scenarios", type=Path, default=DEFAULT_SEED_SCENARIOS)
    parser.add_argument("--stage1-prompt", type=Path, default=DEFAULT_STAGE1_PROMPT)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--provider", choices=("openai", "bailian", "auto"), default="openai")
    parser.add_argument("--model", default="gpt-4o")
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--id-mode",
        choices=("full", "source", "typical_suffix"),
        default="full",
        help=(
            "full keeps the selected sample_id (e.g. sample_0353__to_guilt); "
            "source writes sample_0353; typical_suffix writes sample_0353__typical."
        ),
    )
    parser.add_argument("--fresh", action="store_true", help="Clear outputs before running.")
    args = parser.parse_args()

    if not args.sample_file.is_absolute():
        args.sample_file = REPO_ROOT / args.sample_file
    if not args.seed_scenarios.is_absolute():
        args.seed_scenarios = REPO_ROOT / args.seed_scenarios
    if not args.stage1_prompt.is_absolute():
        args.stage1_prompt = REPO_ROOT / args.stage1_prompt
    if not args.out_dir.is_absolute():
        args.out_dir = REPO_ROOT / args.out_dir

    args.out_dir.mkdir(parents=True, exist_ok=True)
    output_path = args.out_dir / "scenarios.jsonl"
    log_path = args.out_dir / "generation_log.jsonl"
    if args.fresh:
        output_path.write_text("", encoding="utf-8")
        log_path.write_text("", encoding="utf-8")
    else:
        output_path.touch()
        log_path.touch()

    if args.model:
        os.environ["SEED2SCENARIO_MODEL"] = args.model
    rs.API_KEY, rs.BASE_URL, rs.MODEL, rs.REASONING_EFFORT, rs.ENABLE_THINKING = (
        rs.resolve_api_settings(args.provider)
    )

    sample_ids = selected_sample_ids(args.sample_file)
    if args.limit is not None:
        sample_ids = sample_ids[: args.limit]
    seed_index = load_seed_index(args.seed_scenarios)
    done = set() if args.fresh else existing_ids(output_path)
    dim_static = {dim: rs.build_dim_static(dim) for dim in DIM_ORDER}
    step1_template = args.stage1_prompt.read_text(encoding="utf-8").strip()
    step2_header = rs.load_prompt("step2_shared_header")
    step3_header = rs.load_prompt("step3_scenario_summary")

    tasks: list[dict[str, Any]] = []
    for sample_id in sample_ids:
        seed_id = source_sample_id(sample_id)
        if seed_id not in seed_index:
            raise KeyError(f"{seed_id} not found in {args.seed_scenarios}")
        record_id = output_id_for(sample_id, seed_id, args.id_mode)
        if record_id in done:
            continue
        tasks.append(
            {
                "sample_id": sample_id,
                "seed_id": seed_id,
                "seed_row": seed_index[seed_id],
                "dim_static": dim_static,
                "step1_template": step1_template,
                "step2_header": step2_header,
                "step3_header": step3_header,
                "id_mode": args.id_mode,
                "stage1_prompt_path": args.stage1_prompt,
                "seed_scenarios": args.seed_scenarios,
            }
        )

    print(
        " ".join(
            [
                f"samples={len(sample_ids)}",
                f"tasks={len(tasks)}",
                f"workers={args.workers}",
                f"provider={args.provider}",
                f"model={rs.MODEL}",
                f"out={output_path}",
            ]
        ),
        flush=True,
    )

    completed = 0
    failed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_task = {executor.submit(generate_one, task): task for task in tasks}
        for future in as_completed(future_to_task):
            task = future_to_task[future]
            sample_id = task["sample_id"]
            try:
                record = future.result()
            except Exception as exc:  # noqa: BLE001
                failed += 1
                append_jsonl(
                    log_path,
                    {"status": "error", "sample_id": sample_id, "error": repr(exc)},
                )
                print(f"[error] {sample_id}: {exc!r}", flush=True)
                continue

            append_jsonl(output_path, record)
            completed += 1
            append_jsonl(
                log_path,
                {
                    "status": "ok",
                    "sample_id": sample_id,
                    "id": record["id"],
                    "emotion": record["emotion"],
                },
            )
            if completed % 10 == 0 or completed == len(tasks):
                print(f"progress completed={completed}/{len(tasks)} failed={failed}", flush=True)

    print(f"done completed={completed} failed={failed}", flush=True)
    print(f"output={output_path}", flush=True)
    print(f"log={log_path}", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

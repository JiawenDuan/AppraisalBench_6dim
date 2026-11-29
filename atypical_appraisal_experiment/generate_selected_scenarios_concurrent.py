#!/usr/bin/env python3
"""Generate scenarios for the selected atypical appraisal seed files concurrently."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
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
ATYPICAL_DIR = REPO_ROOT / "atypical_appraisal_framing"
if str(ATYPICAL_DIR) not in sys.path:
    sys.path.insert(0, str(ATYPICAL_DIR))

import run_seed2scenario as rs  # noqa: E402
from appraisal_dimensions_static import DIM_META, DIM_ORDER  # noqa: E402
from run_one_seed2scenario import (  # noqa: E402
    STATE_FNS,
    appraisal_block,
    build_atypical_generation_prefix,
    build_atypical_step3_prompt,
    overlay_values,
    read_jsonl,
)


SELECTED_CATEGORIES = [
    "anger_to_guilt_rc",
    "anger_to_shame_rc",
    "sadness_to_guilt_rc_circ",
    "sadness_to_shame_rc_circ",
    "anger_to_fear_certainty_circumstance",
    "anger_to_sadness_circumstance_effort",
    "fear_to_anger_certainty_circumstance",
    "fear_to_sadness_certainty_effort",
    "guilt_to_sadness_rc_circ",
    "shame_to_sadness_rc_circ",
    "sadness_to_anger_circumstance_effort",
    "sadness_to_fear_certainty_effort",
    "joy_to_disgust_pleasant_attention",
    "sadness_to_disgust_attention_circumstance",
    "shame_to_disgust_rc_attention",
    "guilt_to_disgust_rc_attention",
]


DEFAULT_OUT_DIR = (
    REPO_ROOT / "atypical_appraisal_framing" / "output" / "selected_16_gpt4o_scenarios"
)


_thread_local = threading.local()


def get_thread_client():
    client = getattr(_thread_local, "client", None)
    if client is None:
        client = rs.get_client()
        _thread_local.client = client
    return client


def find_seed_file(category: str) -> Path:
    candidates = [
        REPO_ROOT / "atypical_appraisal_framing" / "1d" / "seeds" / f"{category}.jsonl",
        REPO_ROOT / "atypical_appraisal_framing" / "2d" / "seed" / f"{category}.jsonl",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(category)


def existing_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    ids: set[str] = set()
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except json.JSONDecodeError:
            continue
        if rec.get("id"):
            ids.add(str(rec["id"]))
    return ids


def build_dim_blocks(values: dict[str, int], dim_static: dict[str, Any], dims: list[str]) -> str:
    return "\n\n".join(
        rs.build_dimension_block(
            dim_key=dim,
            state_text=STATE_FNS[dim](values[dim]),
            dim_static=dim_static[dim],
            dim_meta=DIM_META[dim],
        )
        for dim in dims
    )


def generate_one(task: dict[str, Any]) -> dict[str, Any]:
    seed_file: Path = task["seed_file"]
    seed_row: dict[str, Any] = task["seed_row"]
    index: int = task["index"]
    dim_static: dict[str, Any] = task["dim_static"]
    step1_header: str = task["step1_header"]
    step2_header: str = task["step2_header"]
    step3_header: str = task["step3_header"]

    client = get_thread_client()
    values = overlay_values(seed_row)
    seed_event = seed_row["seed_event"]
    target_emotion = str(seed_row["target emotion"]).strip().lower()
    source_emotion = str(seed_row["emotion"]).strip().lower()
    sampleid = seed_row["sampleid"]
    anchor_dims = [dim for dim in DIM_ORDER if values[dim] in (0, 3)]
    softer_dims = [dim for dim in DIM_ORDER if values[dim] in (1, 2)]
    converted = seed_row.get("converted_appraisal_values") or {}
    prefix = build_atypical_generation_prefix(target_emotion, source_emotion, converted)

    expansions: dict[str, dict[str, str]] = {}
    if anchor_dims:
        # Batch polar (0/3) dims so long step1 outputs are less likely to truncate.
        step1_batch_size = 3
        for batch_start in range(0, len(anchor_dims), step1_batch_size):
            batch_dims = anchor_dims[batch_start : batch_start + step1_batch_size]
            step1_prompt = prefix + "\n\n" + step1_header.replace("{EVENT}", seed_event).replace(
                "{DIMENSION_BLOCKS}", build_dim_blocks(values, dim_static, batch_dims)
            )
            parsed = rs.call_and_parse_with_retry(
                client=client,
                prompt=step1_prompt,
                expected_labels=rs.dual_track_expected_output_labels(batch_dims),
                step_name=f"{sampleid} step1 batch {batch_start // step1_batch_size + 1}",
            )
            expansions.update(rs.merge_dual_track_parsed(batch_dims, parsed))

    if softer_dims:
        expanded_scenario_text = rs.build_expanded_scenario_text(expansions, anchor_dims, seed_event)
        step2_prompt = prefix + "\n\n" + step2_header.replace(
            "{EXPANDED_SCENARIO}", expanded_scenario_text
        ).replace("{DIMENSION_BLOCKS}", build_dim_blocks(values, dim_static, softer_dims))
        parsed = rs.call_and_parse_with_retry(
            client=client,
            prompt=step2_prompt,
            expected_labels=rs.dual_track_expected_output_labels(softer_dims),
            step_name=f"{sampleid} step2",
        )
        expansions.update(rs.merge_dual_track_parsed(softer_dims, parsed))

    missing = [dim for dim in DIM_ORDER if dim not in expansions]
    if missing:
        raise RuntimeError(f"Missing expansions for {sampleid}: {missing}")

    step3_prompt = build_atypical_step3_prompt(
        seed_event,
        target_emotion,
        source_emotion,
        expansions,
        step3_header,
        converted,
    )
    integrated = rs.integrate_scenario_with_llm(client, step3_prompt)

    return {
        "id": f"{sampleid}__to_{target_emotion}",
        "source_sampleid": sampleid,
        "source_emotion": seed_row["emotion"],
        "emotion": target_emotion,
        "seed_event": seed_event,
        "scenario": integrated,
        "appraisals": {dim: appraisal_block(dim, values[dim], expansions) for dim in DIM_ORDER},
        "original_appraisal_values": {
            dim: int(seed_row["appraisals"][dim]["value"]) for dim in DIM_ORDER
        },
        "converted_appraisal_values": seed_row.get("converted_appraisal_values") or {},
        "generation_appraisal_values": seed_row.get("generation_appraisal_values") or values,
        "generation_appraisal_value_source": seed_row.get("generation_appraisal_value_source"),
        "rule1_margin_top1_top2": seed_row.get("rule1_margin_top1_top2"),
        "rule2_margin_top1_top2": seed_row.get("rule2_margin_top1_top2"),
        "source_file": str(seed_file.relative_to(REPO_ROOT)),
        "source_index": index,
        "model": rs.MODEL,
    }


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", choices=("openai", "bailian", "auto"), default="openai")
    parser.add_argument("--model", default="gpt-4o")
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--fresh", action="store_true", help="Clear existing outputs first.")
    args = parser.parse_args()

    if not args.out_dir.is_absolute():
        args.out_dir = REPO_ROOT / args.out_dir
    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.model:
        os.environ["SEED2SCENARIO_MODEL"] = args.model
    rs.API_KEY, rs.BASE_URL, rs.MODEL, rs.REASONING_EFFORT, rs.ENABLE_THINKING = rs.resolve_api_settings(
        args.provider
    )

    combined_path = args.out_dir / "combined_scenarios.jsonl"
    log_path = args.out_dir / "generation_log.jsonl"
    if args.fresh:
        combined_path.write_text("", encoding="utf-8")
        log_path.write_text("", encoding="utf-8")
        for category in SELECTED_CATEGORIES:
            out_path = args.out_dir / f"{category}.jsonl"
            if out_path.exists():
                out_path.write_text("", encoding="utf-8")
    else:
        combined_path.touch()
        log_path.touch()

    dim_static = {dim: rs.build_dim_static(dim) for dim in DIM_ORDER}
    shared = {
        "dim_static": dim_static,
        "step1_header": rs.load_prompt("step1_shared_header"),
        "step2_header": rs.load_prompt("step2_shared_header"),
        "step3_header": rs.load_prompt("step3_scenario_summary"),
    }

    combined_done = existing_ids(combined_path)
    tasks: list[dict[str, Any]] = []
    for category in SELECTED_CATEGORIES:
        seed_file = find_seed_file(category)
        out_path = args.out_dir / f"{category}.jsonl"
        if args.fresh:
            done = set()
        else:
            done = existing_ids(out_path) | combined_done
        for index, seed_row in enumerate(read_jsonl(seed_file)):
            target_emotion = str(seed_row["target emotion"]).strip().lower()
            record_id = f"{seed_row['sampleid']}__to_{target_emotion}"
            if record_id in done:
                continue
            tasks.append(
                {
                    "category": category,
                    "seed_file": seed_file,
                    "seed_row": seed_row,
                    "index": index,
                    **shared,
                }
            )

    print(
        f"categories={len(SELECTED_CATEGORIES)} tasks={len(tasks)} workers={args.workers} out_dir={args.out_dir}",
        flush=True,
    )
    completed = 0
    failed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_task = {executor.submit(generate_one, task): task for task in tasks}
        for future in as_completed(future_to_task):
            task = future_to_task[future]
            category = task["category"]
            sampleid = task["seed_row"].get("sampleid")
            try:
                record = future.result()
            except Exception as exc:  # noqa: BLE001
                failed += 1
                append_jsonl(
                    log_path,
                    {
                        "status": "error",
                        "category": category,
                        "sampleid": sampleid,
                        "error": repr(exc),
                    },
                )
                print(f"[error] {category} {sampleid}: {exc!r}", flush=True)
                continue

            append_jsonl(args.out_dir / f"{category}.jsonl", record)
            append_jsonl(combined_path, record)
            completed += 1
            append_jsonl(
                log_path,
                {
                    "status": "ok",
                    "category": category,
                    "sampleid": sampleid,
                    "id": record["id"],
                },
            )
            if completed % 10 == 0 or completed == len(tasks):
                print(f"progress completed={completed}/{len(tasks)} failed={failed}", flush=True)

    print(f"done completed={completed} failed={failed}", flush=True)
    print(f"combined={combined_path.relative_to(REPO_ROOT)}", flush=True)
    print(f"log={log_path.relative_to(REPO_ROOT)}", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

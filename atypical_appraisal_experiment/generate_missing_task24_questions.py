#!/usr/bin/env python3
"""Append Task2/Task4 question rows only for missing scenario ids."""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import random
from pathlib import Path

from generate_task24_questions import (
    DIMENSIONS,
    DISTRACTOR_MAP,
    STATE_TEXT,
    load_stems,
    render_dialog,
)


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def existing_ids_by_dim(output_dir: Path) -> dict[str, set[str]]:
    out: dict[str, set[str]] = {}
    for dim in DIMENSIONS:
        path = output_dir / f"{dim}.jsonl"
        ids: set[str] = set()
        if path.exists():
            for row in read_jsonl(path):
                sid = row.get("scenario_id")
                if sid:
                    ids.add(str(sid))
        out[dim] = ids
    return out


def build_record(
    scenario_row: dict,
    dim: str,
    *,
    question_stem: str,
    dialog_text: str,
    seed: int,
    scenario_index: int,
) -> dict:
    sid = scenario_row["id"]
    appraisal = (scenario_row.get("appraisals") or {}).get(dim) or {}
    correct_value = int(appraisal.get("value", 0))
    correct_answer = (appraisal.get("appraisal_expansion") or "").strip()
    if not correct_answer:
        correct_answer = STATE_TEXT[dim][correct_value]

    distractor_values = DISTRACTOR_MAP[correct_value]
    options = [correct_answer] + [STATE_TEXT[dim][value] for value in distractor_values]
    # Stable per scenario/dimension, so 16-way parallelism does not affect option order.
    rng = random.Random(f"{seed}:{scenario_index}:{dim}:{sid}")
    rng.shuffle(options)
    option_map = {"A": options[0], "B": options[1], "C": options[2], "D": options[3]}
    correct_option = next(key for key, value in option_map.items() if value == correct_answer)

    return {
        "scenario_id": sid,
        "appraisal_dimension": dim,
        "question_stem": question_stem,
        "scenario": scenario_row.get("scenario", ""),
        "dialog": dialog_text,
        "emotion": scenario_row.get("emotion", ""),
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
    parser.add_argument(
        "--scenarios",
        type=Path,
        default=Path("/home/jiawen/AppraisalBench_6dim/atypical_appraisal_experiment/combined_scenarios.jsonl"),
    )
    parser.add_argument(
        "--dialogs",
        type=Path,
        default=Path("/home/jiawen/AppraisalBench_6dim/atypical_appraisal_experiment/dialog/dialog.jsonl"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("/home/jiawen/AppraisalBench_6dim/atypical_appraisal_experiment/atypical_task24_question"),
    )
    parser.add_argument(
        "--question-stem-ref-dir",
        type=Path,
        default=Path("/home/jiawen/AppraisalBench_6dim/output/evaluation/task2_question"),
    )
    parser.add_argument(
        "--missing-report",
        type=Path,
        default=Path(
            "/home/jiawen/AppraisalBench_6dim/atypical_appraisal_experiment/atypical_task24_question/missing_ids_report.json"
        ),
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=16)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    scenarios = read_jsonl(args.scenarios)
    stems = load_stems(args.question_stem_ref_dir)
    existing = existing_ids_by_dim(args.output_dir)
    dialogs = {row.get("scenario_id"): row for row in read_jsonl(args.dialogs)}

    missing_by_dim: dict[str, list[str]] = {dim: [] for dim in DIMENSIONS}
    tasks: list[tuple[int, dict, str]] = []
    for scenario_index, scenario_row in enumerate(scenarios):
        sid = scenario_row["id"]
        for dim in DIMENSIONS:
            if sid not in existing[dim]:
                missing_by_dim[dim].append(sid)
                tasks.append((scenario_index, scenario_row, dim))

    missing_any = sorted({sid for ids in missing_by_dim.values() for sid in ids})
    report = {
        "combined_count": len(scenarios),
        "missing_any_count": len(missing_any),
        "missing_task_count": len(tasks),
        "missing_by_dim_counts": {dim: len(ids) for dim, ids in missing_by_dim.items()},
        "missing_by_dim": missing_by_dim,
        "missing_any": missing_any,
    }
    args.missing_report.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        f"combined={len(scenarios)} missing_any={len(missing_any)} "
        f"missing_task_rows={len(tasks)} workers={args.workers}",
        flush=True,
    )
    if not tasks:
        return

    results: dict[str, list[dict]] = {dim: [] for dim in DIMENSIONS}

    def run_one(task: tuple[int, dict, str]) -> tuple[str, dict]:
        scenario_index, scenario_row, dim = task
        dialog_text = render_dialog(dialogs.get(scenario_row["id"], {}).get("conversation", []))
        return dim, build_record(
            scenario_row,
            dim,
            question_stem=stems[dim],
            dialog_text=dialog_text,
            seed=args.seed,
            scenario_index=scenario_index,
        )

    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as executor:
        futures = [executor.submit(run_one, task) for task in tasks]
        done = 0
        for future in as_completed(futures):
            dim, record = future.result()
            results[dim].append(record)
            done += 1
            if done % 500 == 0 or done == len(tasks):
                print(f"built={done}/{len(tasks)}", flush=True)

    for dim in DIMENSIONS:
        if not results[dim]:
            continue
        path = args.output_dir / f"{dim}.jsonl"
        with path.open("a", encoding="utf-8") as f:
            for record in sorted(results[dim], key=lambda row: row["scenario_id"]):
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
        print(f"{dim}: appended={len(results[dim])}", flush=True)


if __name__ == "__main__":
    main()

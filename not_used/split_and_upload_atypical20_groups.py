#!/usr/bin/env python3
"""Split atypical-20 human eval into 3 groups of 7 and upload to Argilla.

Groups (one duplicate across groups is OK):
  1: scenario_order 1-7
  2: scenario_order 8-14
  3: scenario_order 15-20 + repeat scenario_order 1

Datasets:
  atypical_emotion_recognition{1,2,3}
  atypical_appraisal_inference{1,2,3}

Usage:
  ARGILLA_API_KEY=... conda run -n appbench python not_used/split_and_upload_atypical20_groups.py --init --upload
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from copy import deepcopy
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
IN_DIR = _REPO_ROOT / "not_used" / "atypical20_human_eval"
OUT_DIR = IN_DIR / "groups_7x3"
ARGILLA_API_URL = "https://jiawen9920-appraisalbench-argilla.hf.space"
MAX_QUESTIONS_PER_SCENARIO = 6
OPTION_LABELS = ("A", "B", "C", "D", "E")

GROUP_ORDERS: dict[int, list[int]] = {
    1: list(range(1, 8)),
    2: list(range(8, 15)),
    3: list(range(15, 21)) + [1],
}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def by_scenario_order(rows: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    return {int(r["scenario_order"]): r for r in rows}


def renumber_appraisal_stems(row: dict[str, Any], *, new_order: int) -> None:
    old_prefix = re.compile(
        rf"Scenario\s+\d{{3}},\s+Question\s+(\d+)\s+of\s+(\d+)\s+for this scenario\."
    )
    for i in range(1, MAX_QUESTIONS_PER_SCENARIO + 1):
        key = f"question_stem_{i}"
        text = str(row.get(key, "")).strip()
        if not text:
            continue
        count = int(row.get("scenario_question_count", 0)) or 1
        text = old_prefix.sub(
            f"Scenario {new_order:03d}, Question \\1 of {count} for this scenario.",
            text,
            count=1,
        )
        row[key] = text


def split_emotion_row(row: dict[str, Any], *, group: int, new_order: int) -> dict[str, Any]:
    out = deepcopy(row)
    sid = out["scenario_id"]
    out["group"] = group
    out["scenario_order"] = new_order
    out["question_id"] = f"{sid}__emo_baseline_task1_base__g{group}"
    return out


def split_appraisal_row(row: dict[str, Any], *, group: int, new_order: int) -> dict[str, Any]:
    out = deepcopy(row)
    sid = out["scenario_id"]
    out["group"] = group
    out["scenario_order"] = new_order
    out["question_id"] = f"scenario_{new_order:03d}__{sid}__appraisal_inference_base__g{group}"
    renumber_appraisal_stems(out, new_order=new_order)
    return out


def build_groups() -> dict[int, dict[str, list[dict[str, Any]]]]:
    emo_by_order = by_scenario_order(load_jsonl(IN_DIR / "emo_baseline_atypical20_workers_task1_base.jsonl"))
    app_by_order = by_scenario_order(load_jsonl(IN_DIR / "appraisal_inference_atypical20_workers_base.jsonl"))
    manifest = json.loads((IN_DIR / "atypical20_manifest.json").read_text(encoding="utf-8"))
    manifest_by_order = {int(m["scenario_order"]): m for m in manifest}

    groups: dict[int, dict[str, list[dict[str, Any]]]] = {}
    groups_manifest: dict[int, list[dict[str, Any]]] = {}

    for group, orders in GROUP_ORDERS.items():
        emo_rows: list[dict[str, Any]] = []
        app_rows: list[dict[str, Any]] = []
        group_manifest: list[dict[str, Any]] = []
        for new_order, orig_order in enumerate(orders, start=1):
            emo_rows.append(split_emotion_row(emo_by_order[orig_order], group=group, new_order=new_order))
            app_rows.append(split_appraisal_row(app_by_order[orig_order], group=group, new_order=new_order))
            entry = deepcopy(manifest_by_order[orig_order])
            entry["group"] = group
            entry["group_scenario_order"] = new_order
            entry["original_scenario_order"] = orig_order
            group_manifest.append(entry)
        groups[group] = {"emotion": emo_rows, "appraisal": app_rows}
        groups_manifest[group] = group_manifest

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for group, payload in groups.items():
        write_jsonl(OUT_DIR / f"emo_baseline_atypical_group{group}.jsonl", payload["emotion"])
        write_jsonl(OUT_DIR / f"appraisal_inference_atypical_group{group}.jsonl", payload["appraisal"])
        (OUT_DIR / f"atypical_group{group}_manifest.json").write_text(
            json.dumps(groups_manifest[group], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        print(
            f"group {group}: {len(payload['emotion'])} emotion, "
            f"{len(payload['appraisal'])} appraisal -> {OUT_DIR}"
        )

    summary = {
        "groups": {
            str(g): {
                "dataset_emotion": f"atypical_emotion_recognition{g}",
                "dataset_appraisal": f"atypical_appraisal_inference{g}",
                "sample_ids": [r["scenario_id"] for r in payload["emotion"]],
            }
            for g, payload in groups.items()
        }
    }
    (OUT_DIR / "groups_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return groups


def make_client():
    import argilla as rg

    api_key = os.environ.get("ARGILLA_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set ARGILLA_API_KEY before --init or --upload.")
    return rg.Argilla(api_url=ARGILLA_API_URL, api_key=api_key)


def emotion_settings():
    import argilla as rg

    return rg.Settings(
        fields=[
            rg.TextField(
                name="prompt_text",
                title="Task (full model prompt — read entirely before answering)",
            ),
        ],
        questions=[
            rg.LabelQuestion(
                name="emotion",
                title="What is the Experiencer's emotion towards the event.",
                labels=["Anger", "Disgust", "Fear", "Guilt", "Joy", "Sadness", "Shame", "Not clear"],
                required=True,
            )
        ],
        guidelines="Read the prompt in full, then pick the single best-fitting emotion label.",
        allow_extra_metadata=True,
    )


def appraisal_settings():
    import argilla as rg

    return rg.Settings(
        fields=[
            rg.TextField(name="prompt_text", title="Background: conversation"),
            *[
                rg.TextField(name=f"question_stem_{i}", title=f"Question stem {i}")
                for i in range(1, MAX_QUESTIONS_PER_SCENARIO + 1)
            ],
        ],
        questions=[
            *[
                rg.LabelQuestion(
                    name=f"selected_option_{i}",
                    title=f"For question stem {i}, which option best answers the appraisal question?",
                    labels=list(OPTION_LABELS),
                    required=(i == 1),
                )
                for i in range(1, MAX_QUESTIONS_PER_SCENARIO + 1)
            ]
        ],
        guidelines=(
            "Read the conversation and answer only the question stems shown for this scenario. "
            "Some records have fewer than six question stems; leave unused question slots blank."
        ),
        allow_extra_metadata=True,
    )


def emotion_record(row: dict[str, Any]):
    import argilla as rg

    return rg.Record(
        fields={"prompt_text": row["prompt_text"]},
        metadata={
            "question_id": row["question_id"],
            "scenario_id": row["scenario_id"],
            "task_key": row["task_key"],
            "setting": row["setting"],
            "cohort": row.get("cohort", ""),
            "group": row.get("group", 0),
            "scenario_order": row.get("scenario_order", 0),
            "gold_emotion": row.get("gold_emotion", ""),
        },
    )


def appraisal_record(row: dict[str, Any]):
    import argilla as rg

    fields = {"prompt_text": row["prompt_text"]}
    for i in range(1, MAX_QUESTIONS_PER_SCENARIO + 1):
        fields[f"question_stem_{i}"] = row.get(f"question_stem_{i}", "")
    return rg.Record(
        fields=fields,
        metadata={
            "question_id": row["question_id"],
            "scenario_id": row["scenario_id"],
            "question_type": row.get("question_type", "appraisal_inference"),
            "task_key": row.get("task_key", ""),
            "setting": row.get("setting", ""),
            "emotion": row.get("emotion", ""),
            "cohort": row.get("cohort", ""),
            "group": row.get("group", 0),
            "appraisal_dimension_keys": row.get("appraisal_dimension_keys", []),
            "scenario_order": row.get("scenario_order", 0),
            "scenario_question_count": row.get("scenario_question_count", 0),
        },
    )


def init_and_upload(
    groups: dict[int, dict[str, list[dict[str, Any]]]],
    *,
    recreate: bool,
    suffix_by_group: dict[int, int] | None = None,
    only_groups: set[int] | None = None,
) -> None:
    import argilla as rg

    client = make_client()
    emo_settings = emotion_settings()
    app_settings = appraisal_settings()
    suffix_by_group = suffix_by_group or {}

    for group in sorted(groups):
        if only_groups is not None and group not in only_groups:
            continue
        tag = suffix_by_group.get(group, group)
        emo_name = f"atypical_emotion_recognition{tag}"
        app_name = f"atypical_appraisal_inference{tag}"
        for name, settings, rows, converter in (
            (emo_name, emo_settings, groups[group]["emotion"], emotion_record),
            (app_name, app_settings, groups[group]["appraisal"], appraisal_record),
        ):
            existing = client.datasets(name=name)
            if existing is not None:
                if recreate:
                    existing.delete()
                    print(f"Deleted existing dataset: {name}")
                else:
                    print(f"Dataset already exists, skipping create: {name}")
                    ds = existing
                    if not ds.settings.allow_extra_metadata:
                        ds.settings.allow_extra_metadata = True
                        ds.update()
                    ds.records.log([converter(r) for r in rows])
                    print(f"Logged {len(rows)} records -> {name}")
                    continue
            ds = rg.Dataset(name=name, settings=settings, client=client)
            ds.create()
            print(f"Created dataset: {name}")
            ds.records.log([converter(r) for r in rows])
            print(f"Logged {len(rows)} records -> {name}")


def main() -> None:
    p = argparse.ArgumentParser(description="Split atypical-20 into 3x7 groups and upload.")
    p.add_argument("--init", action="store_true", help="Create datasets (alias for upload with create).")
    p.add_argument("--upload", action="store_true", help="Upload grouped JSONL to Argilla.")
    p.add_argument(
        "--recreate",
        action="store_true",
        help="Delete and recreate datasets if they already exist.",
    )
    p.add_argument(
        "--only-group",
        type=int,
        choices=[1, 2, 3],
        help="Upload only this group (default: all groups).",
    )
    p.add_argument(
        "--suffix",
        type=int,
        help="Dataset name suffix instead of group number (e.g. --only-group 1 --suffix 4).",
    )
    args = p.parse_args()

    groups = build_groups()
    if args.upload or args.init:
        only_groups = {args.only_group} if args.only_group else None
        suffix_by_group = (
            {args.only_group: args.suffix}
            if args.only_group is not None and args.suffix is not None
            else None
        )
        init_and_upload(
            groups,
            recreate=args.recreate,
            suffix_by_group=suffix_by_group,
            only_groups=only_groups,
        )


if __name__ == "__main__":
    main()

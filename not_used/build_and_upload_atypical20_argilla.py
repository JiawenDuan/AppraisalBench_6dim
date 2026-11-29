#!/usr/bin/env python3
"""Build and optionally upload atypical-20 human eval items to Argilla.

Combines:
- 10 clear-cue model-missed samples (top picks from clear_cue_top15)
- 10 random both-models-correct samples (seed42)

Outputs under ``not_used/atypical20_human_eval/``:
- ``atypical20_manifest.json``
- ``emo_baseline_atypical20_workers_task1_base.jsonl``
- ``appraisal_inference_atypical20_workers_base.jsonl``

Usage:
  conda run -n appbench python not_used/build_and_upload_atypical20_argilla.py
  ARGILLA_API_KEY=... conda run -n appbench python not_used/build_and_upload_atypical20_argilla.py --init --upload
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT / "seed2scenario") not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT / "seed2scenario"))

from appraisal_dimensions_static import DIM_META  # noqa: E402

MISSED_SAMPLE_IDS: tuple[str, ...] = (
    "sample_0542__to_disgust",
    "sample_0388__to_anger",
    "sample_0415__to_anger",
    "sample_0930__to_anger",
    "sample_0251__to_anger",
    "sample_0447__to_fear",
    "sample_0353__to_fear",
    "sample_0072__to_shame",
    "sample_0103__to_shame",
    "sample_0253__to_sadness",
)

DIM_ORDER: tuple[str, ...] = (
    "attention",
    "certainty",
    "effort",
    "pleasantness",
    "responsibility_control",
    "circumstance",
)

OPTION_LABELS = ("A", "B", "C", "D", "E")
MAX_QUESTIONS_PER_SCENARIO = 6

CLEAR_CUE_PATH = _REPO_ROOT / "not_used" / "clear_cue_top15_base_cases.json"
BOTH_CORRECT_PATH = _REPO_ROOT / "not_used" / "both_models_correct_random10_seed42.json"
TASK24_DIR = _REPO_ROOT / "atypical" / "evaluation" / "task24_question"
PROMPT_BASE = _REPO_ROOT / "evaluator" / "prompt" / "task1" / "eval_emotion_base.txt"
OUT_DIR = _REPO_ROOT / "not_used" / "atypical20_human_eval"

ARGILLA_API_URL = "https://jiawen9920-appraisalbench-argilla.hf.space"
EMOTION_DATASET = "atypical20_emotion_recognition_base"
APPRAISAL_DATASET = "atypical20_appraisal_inference_base"


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def dialog_block(dialog_record: dict[str, Any]) -> str:
    lines: list[str] = []
    for turn in dialog_record.get("conversation", []):
        for role, content in turn.items():
            lines.append(f"{role}: {content}")
    return "\n".join(lines)


def build_prompt_base(template: str, dialog_record: dict[str, Any]) -> str:
    intro = template.split("\n\n", 1)[0].strip()
    return "\n\n".join([intro, "The dialog:", dialog_block(dialog_record)])


def bold_dimension_in_question(row: dict[str, Any]) -> str:
    stem = str(row.get("question_stem", "")).strip()
    dim_key = str(row.get("appraisal_dimension", "")).strip().lower()
    phrases_by_dim = {
        "attention": ["attention"],
        "certainty": ["certain"],
        "effort": ["mental or physical effort", "effort"],
        "pleasantness": ["pleasant or unpleasant"],
        "responsibility_control": ["control", "personal responsibility", "influence"],
        "circumstance": ["changed or influenced by anyone"],
    }
    bolded = stem
    changed = False
    for phrase in phrases_by_dim.get(dim_key, []):
        pattern = re.compile(re.escape(phrase), flags=re.IGNORECASE)
        if pattern.search(bolded):
            bolded = pattern.sub(lambda m: f"**{m.group(0)}**", bolded, count=1)
            changed = True
    if changed:
        return bolded
    dim_display = DIM_META[dim_key].output_name if dim_key in DIM_META else dim_key
    return f"**{dim_display}**: {stem}"


def option_text(row: dict[str, Any], label: str) -> str:
    if label == "E":
        return "Not clear"
    return str(row.get(f"option_{label}", ""))


def option_block(row: dict[str, Any]) -> str:
    return "\n".join(f"{label}. {option_text(row, label)}" for label in OPTION_LABELS)


def build_question_stem(row: dict[str, Any]) -> str:
    return "\n\n".join(
        [
            "Scenario "
            f"{int(row.get('scenario_order', 0)):03d}, "
            f"Question {row.get('question_index')} of {row.get('question_count')} for this scenario.",
            f"Question: {bold_dimension_in_question(row)}",
            option_block(row),
        ],
    )


def clear_cue_row_to_task24(clear_cue_case: dict[str, Any], dim_key: str) -> dict[str, Any]:
    task2 = clear_cue_case["task2_base"][dim_key]
    options = task2["options"]
    return {
        "scenario_id": clear_cue_case["sample_id"],
        "appraisal_dimension": dim_key,
        "question_stem": task2["question_stem"],
        "emotion": clear_cue_case["target_emotion"],
        "option_A": options["A"],
        "option_B": options["B"],
        "option_C": options["C"],
        "option_D": options["D"],
        "correct_option": task2["gold_option"],
        "correct_value": task2["gold_value"],
    }


def load_task24_by_sid() -> dict[str, dict[str, dict[str, Any]]]:
    by_sid: dict[str, dict[str, dict[str, Any]]] = {}
    for dim_key in DIM_ORDER:
        path = TASK24_DIR / f"{dim_key}.jsonl"
        for row in load_jsonl(path):
            by_sid.setdefault(str(row["scenario_id"]), {})[dim_key] = row
    return by_sid


def converted_dims(sample: dict[str, Any]) -> list[str]:
    converted = sample.get("converted_appraisal_values") or {}
    return [dim for dim in DIM_ORDER if dim in converted]


def appraisal_rows_for_sample(
    sample: dict[str, Any],
    *,
    clear_cue_by_id: dict[str, dict[str, Any]],
    task24_by_sid: dict[str, dict[str, dict[str, Any]]],
) -> list[dict[str, Any]]:
    sid = sample["sample_id"]
    dims = converted_dims(sample)
    rows: list[dict[str, Any]] = []
    for dim_key in dims:
        if sid in clear_cue_by_id and dim_key in clear_cue_by_id[sid].get("task2_base", {}):
            row = clear_cue_row_to_task24(clear_cue_by_id[sid], dim_key)
        else:
            row = task24_by_sid.get(sid, {}).get(dim_key)
            if row is None:
                raise KeyError(f"Missing task24 question for {sid}/{dim_key}")
        if int(row.get("correct_value", -1)) not in (0, 3):
            continue
        row = dict(row)
        row["dialog"] = dialog_block(sample["dialog"])
        rows.append(row)
    if not rows:
        raise ValueError(f"No eligible appraisal questions for {sid}")
    return rows


def grouped_appraisal_row(
    *,
    scenario_order: int,
    sid: str,
    emotion: str,
    scenario_rows: list[dict[str, Any]],
    cohort: str,
) -> dict[str, Any]:
    fields: dict[str, str] = {"prompt_text": str(scenario_rows[0]["dialog"]).strip()}
    for i in range(1, MAX_QUESTIONS_PER_SCENARIO + 1):
        fields[f"question_stem_{i}"] = ""
    for idx, row in enumerate(scenario_rows, start=1):
        row["scenario_order"] = scenario_order
        row["question_index"] = idx
        row["question_count"] = len(scenario_rows)
        fields[f"question_stem_{idx}"] = build_question_stem(row)

    return {
        "question_id": f"scenario_{scenario_order:03d}__{sid}__appraisal_inference_base",
        "question_type": "appraisal_inference",
        "task_key": "task_base",
        "setting": "base",
        "scenario_id": sid,
        "emotion": emotion,
        "cohort": cohort,
        "scenario_order": scenario_order,
        "scenario_question_count": len(scenario_rows),
        "appraisal_dimension_keys": [str(r["appraisal_dimension"]) for r in scenario_rows],
        "prompt_text": fields["prompt_text"],
        **{f"question_stem_{i}": fields[f"question_stem_{i}"] for i in range(1, MAX_QUESTIONS_PER_SCENARIO + 1)},
        "gold_option_labels": [str(r["correct_option"]).strip().upper() for r in scenario_rows],
    }


def emotion_row(
    *,
    sid: str,
    emotion: str,
    prompt_text: str,
    cohort: str,
    scenario_order: int,
) -> dict[str, Any]:
    gold_lower = emotion.strip().lower()
    return {
        "question_id": f"{sid}__emo_baseline_task1_base",
        "scenario_id": sid,
        "task_key": "task1_base",
        "setting": "base",
        "cohort": cohort,
        "scenario_order": scenario_order,
        "prompt_text": prompt_text,
        "gold_emotion": gold_lower,
        "gold_emotion_display": gold_lower.title(),
    }


def build_manifest() -> list[dict[str, Any]]:
    clear_cue_cases = load_json(CLEAR_CUE_PATH)
    clear_cue_by_id = {c["sample_id"]: c for c in clear_cue_cases}
    missed = [clear_cue_by_id[sid] for sid in MISSED_SAMPLE_IDS]
    both_correct = load_json(BOTH_CORRECT_PATH)

    manifest: list[dict[str, Any]] = []
    for i, case in enumerate(missed, start=1):
        manifest.append(
            {
                "scenario_order": i,
                "sample_id": case["sample_id"],
                "cohort": "clear_cue_missed",
                "source_emotion": case["source_emotion"],
                "target_emotion": case["target_emotion"],
                "converted_appraisal_values": case["converted_appraisal_values"],
            }
        )
    for j, case in enumerate(both_correct, start=len(missed) + 1):
        manifest.append(
            {
                "scenario_order": j,
                "sample_id": case["sample_id"],
                "cohort": "both_models_correct",
                "source_emotion": case["source_emotion"],
                "target_emotion": case["target_emotion"],
                "converted_appraisal_values": case["converted_appraisal_values"],
            }
        )
    return manifest


def build_outputs() -> tuple[Path, Path, Path]:
    manifest = build_manifest()
    clear_cue_cases = load_json(CLEAR_CUE_PATH)
    clear_cue_by_id = {c["sample_id"]: c for c in clear_cue_cases}
    both_correct = load_json(BOTH_CORRECT_PATH)
    sample_by_id: dict[str, dict[str, Any]] = {
        c["sample_id"]: c for c in clear_cue_by_id.values() if c["sample_id"] in MISSED_SAMPLE_IDS
    }
    for case in both_correct:
        sample_by_id[case["sample_id"]] = case

    tpl_base = PROMPT_BASE.read_text(encoding="utf-8")
    task24_by_sid = load_task24_by_sid()

    emotion_rows: list[dict[str, Any]] = []
    appraisal_rows: list[dict[str, Any]] = []

    for entry in manifest:
        sid = entry["sample_id"]
        sample = sample_by_id[sid]
        cohort = entry["cohort"]
        order = entry["scenario_order"]
        emotion = entry["target_emotion"]

        emotion_rows.append(
            emotion_row(
                sid=sid,
                emotion=emotion,
                prompt_text=build_prompt_base(tpl_base, sample["dialog"]),
                cohort=cohort,
                scenario_order=order,
            )
        )

        scenario_q_rows = appraisal_rows_for_sample(
            sample,
            clear_cue_by_id=clear_cue_by_id,
            task24_by_sid=task24_by_sid,
        )
        appraisal_rows.append(
            grouped_appraisal_row(
                scenario_order=order,
                sid=sid,
                emotion=emotion,
                scenario_rows=scenario_q_rows,
                cohort=cohort,
            )
        )

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT_DIR / "atypical20_manifest.json"
    emotion_path = OUT_DIR / "emo_baseline_atypical20_workers_task1_base.jsonl"
    appraisal_path = OUT_DIR / "appraisal_inference_atypical20_workers_base.jsonl"

    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with emotion_path.open("w", encoding="utf-8") as f:
        for row in emotion_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    with appraisal_path.open("w", encoding="utf-8") as f:
        for row in appraisal_rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    print(f"wrote manifest ({len(manifest)} samples) -> {manifest_path}")
    print(f"wrote emotion rows ({len(emotion_rows)}) -> {emotion_path}")
    print(f"wrote appraisal rows ({len(appraisal_rows)}) -> {appraisal_path}")
    return emotion_path, appraisal_path, manifest_path


def make_argilla_client():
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


def init_datasets() -> None:
    import argilla as rg

    client = make_argilla_client()
    for name, settings in (
        (EMOTION_DATASET, emotion_settings()),
        (APPRAISAL_DATASET, appraisal_settings()),
    ):
        existing = client.datasets(name=name)
        if existing is not None:
            print(f"Dataset already exists, skipping create: {name}")
            continue
        rg.Dataset(name=name, settings=settings, client=client).create()
        print(f"Created dataset: {name}")


def upload_jsonl(dataset_name: str, jsonl_path: Path, *, row_to_record) -> None:
    client = make_argilla_client()
    dataset = client.datasets(name=dataset_name)
    if dataset is None:
        raise FileNotFoundError(f"Dataset {dataset_name!r} not found. Run with --init first.")
    if not dataset.settings.allow_extra_metadata:
        dataset.settings.allow_extra_metadata = True
        dataset.update()
    rows = load_jsonl(jsonl_path)
    records = [row_to_record(r) for r in rows]
    dataset.records.log(records)
    print(f"Logged {len(records)} records -> {dataset_name}")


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
            "appraisal_dimension_keys": row.get("appraisal_dimension_keys", []),
            "scenario_order": row.get("scenario_order", 0),
            "scenario_question_count": row.get("scenario_question_count", 0),
        },
    )


def main() -> None:
    p = argparse.ArgumentParser(description="Build/upload atypical-20 human eval to Argilla.")
    p.add_argument("--init", action="store_true", help="Create Argilla datasets if missing.")
    p.add_argument("--upload", action="store_true", help="Upload built JSONL to Argilla.")
    p.add_argument("--build-only", action="store_true", help="Only build JSONL (default if no upload).")
    args = p.parse_args()

    emotion_path, appraisal_path, _ = build_outputs()

    if args.init:
        init_datasets()

    if args.upload:
        upload_jsonl(EMOTION_DATASET, emotion_path, row_to_record=emotion_record)
        upload_jsonl(APPRAISAL_DATASET, appraisal_path, row_to_record=appraisal_record)


if __name__ == "__main__":
    main()

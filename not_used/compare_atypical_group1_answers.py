#!/usr/bin/env python3
"""Export Argilla atypical group responses and compare against local gold."""

from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import argilla as rg

REPO = Path(__file__).resolve().parents[1]
GROUP_DIR = REPO / "not_used" / "atypical20_human_eval" / "groups_7x3"
OUT_DIR = GROUP_DIR / "exports"
API_URL = "https://jiawen9920-appraisalbench-argilla.hf.space"


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [jsonable(v) for v in value]
    if hasattr(value, "to_dict"):
        return jsonable(value.to_dict())
    if hasattr(value, "model_dump"):
        return jsonable(value.model_dump())
    if hasattr(value, "value"):
        return jsonable(value.value)
    if hasattr(value, "__iter__") and not isinstance(value, (str, bytes)):
        try:
            return [jsonable(v) for v in value]
        except TypeError:
            pass
    return str(value)


def norm_emotion(label: str) -> str:
    s = str(label or "").strip().lower().replace("_", " ")
    if s in {"not clear", "notclear"}:
        return "not clear"
    return s


def first_response_value(responses: dict[str, Any], key: str) -> str | None:
    items = responses.get(key) or []
    if not items:
        return None
    val = items[0].get("value") if isinstance(items[0], dict) else items[0]
    return str(val).strip() if val is not None else None


def export_dataset(client: rg.Argilla, name: str, out_path: Path) -> list[dict[str, Any]]:
    dataset = client.datasets(name=name)
    if dataset is None:
        raise SystemExit(f"Dataset not found: {name}")
    rows: list[dict[str, Any]] = []
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with out_path.open("w", encoding="utf-8") as f:
        for idx, record in enumerate(dataset.records, 1):
            responses = record.responses or {}
            item = {
                "dataset_name": name,
                "record_order": idx,
                "id": str(record.id),
                "status": str(record.status),
                "fields": jsonable(record.fields or {}),
                "metadata": jsonable(record.metadata or {}),
                "responses": jsonable(responses),
            }
            rows.append(item)
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    annotated = sum(1 for r in rows if r["responses"])
    print(f"exported {name}: records={len(rows)} annotated={annotated} -> {out_path}")
    return rows


def compare_emotion(
    exports: list[dict[str, Any]],
    gold_rows: list[dict[str, Any]],
    *,
    dataset_name: str,
) -> dict[str, Any]:
    gold_by_sid = {r["scenario_id"]: r for r in gold_rows}
    results = []
    correct = 0
    annotated = 0
    for row in exports:
        sid = row["metadata"]["scenario_id"]
        gold = gold_by_sid[sid]
        pred = first_response_value(row["responses"], "emotion")
        gold_label = norm_emotion(gold["gold_emotion"])
        pred_label = norm_emotion(pred) if pred else None
        match = pred_label == gold_label if pred_label else None
        if pred_label:
            annotated += 1
            if match:
                correct += 1
        results.append(
            {
                "scenario_id": sid,
                "scenario_order": gold.get("scenario_order"),
                "status": row["status"],
                "gold": gold_label,
                "human": pred_label,
                "match": match,
            }
        )
    return {
        "task": "emotion_recognition",
        "dataset": dataset_name,
        "total": len(results),
        "annotated": annotated,
        "correct": correct,
        "accuracy": (correct / annotated) if annotated else None,
        "results": results,
    }


def compare_appraisal(
    exports: list[dict[str, Any]],
    gold_rows: list[dict[str, Any]],
    *,
    dataset_name: str,
) -> dict[str, Any]:
    gold_by_sid = {r["scenario_id"]: r for r in gold_rows}
    scenario_results = []
    total_q = 0
    annotated_q = 0
    correct_q = 0

    for row in exports:
        sid = row["metadata"]["scenario_id"]
        gold = gold_by_sid[sid]
        dims = gold["appraisal_dimension_keys"]
        gold_opts = gold["gold_option_labels"]
        q_results = []
        for i, (dim, gold_opt) in enumerate(zip(dims, gold_opts), start=1):
            total_q += 1
            pred = first_response_value(row["responses"], f"selected_option_{i}")
            match = pred == gold_opt if pred else None
            if pred:
                annotated_q += 1
                if match:
                    correct_q += 1
            q_results.append(
                {
                    "question_number": i,
                    "dimension": dim,
                    "gold": gold_opt,
                    "human": pred,
                    "match": match,
                }
            )
        scenario_results.append(
            {
                "scenario_id": sid,
                "scenario_order": gold.get("scenario_order"),
                "status": row["status"],
                "question_count": len(dims),
                "annotated_count": sum(1 for q in q_results if q["human"]),
                "correct_count": sum(1 for q in q_results if q["match"]),
                "questions": q_results,
            }
        )

    return {
        "task": "appraisal_inference",
        "dataset": dataset_name,
        "scenarios": len(scenario_results),
        "total_questions": total_q,
        "annotated_questions": annotated_q,
        "correct_questions": correct_q,
        "accuracy": (correct_q / annotated_q) if annotated_q else None,
        "results": scenario_results,
    }


def main() -> None:
    import argparse

    p = argparse.ArgumentParser(description="Export and compare atypical group Argilla answers.")
    p.add_argument("--group", type=int, default=1, choices=[1, 2, 3])
    args = p.parse_args()
    group = args.group

    emotion_ds = f"atypical_emotion_recognition{group}"
    appraisal_ds = f"atypical_appraisal_inference{group}"

    api_key = os.environ.get("ARGILLA_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("ARGILLA_API_KEY is required.")

    client = rg.Argilla(api_url=API_URL, api_key=api_key)
    emo_export = export_dataset(client, emotion_ds, OUT_DIR / f"{emotion_ds}.jsonl")
    app_export = export_dataset(client, appraisal_ds, OUT_DIR / f"{appraisal_ds}.jsonl")

    emo_gold = load_jsonl(GROUP_DIR / f"emo_baseline_atypical_group{group}.jsonl")
    app_gold = load_jsonl(GROUP_DIR / f"appraisal_inference_atypical_group{group}.jsonl")

    emo_cmp = compare_emotion(emo_export, emo_gold, dataset_name=emotion_ds)
    app_cmp = compare_appraisal(app_export, app_gold, dataset_name=appraisal_ds)

    summary = {
        "created_at": datetime.now(timezone.utc).isoformat(),
        "group": group,
        "emotion_recognition": emo_cmp,
        "appraisal_inference": app_cmp,
    }
    summary_path = OUT_DIR / f"atypical_group{group}_comparison.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"wrote comparison -> {summary_path}")

    print("\n=== Emotion recognition ===")
    print(f"annotated {emo_cmp['annotated']}/{emo_cmp['total']}, correct {emo_cmp['correct']}, acc={emo_cmp['accuracy']}")
    for r in emo_cmp["results"]:
        mark = "OK" if r["match"] else ("MISSING" if r["human"] is None else "WRONG")
        print(f"  [{mark}] {r['scenario_id']}: gold={r['gold']} human={r['human']}")

    print("\n=== Appraisal inference ===")
    print(
        f"annotated {app_cmp['annotated_questions']}/{app_cmp['total_questions']} questions, "
        f"correct {app_cmp['correct_questions']}, acc={app_cmp['accuracy']}"
    )
    for s in app_cmp["results"]:
        print(f"  {s['scenario_id']}: {s['correct_count']}/{s['question_count']} correct")
        for q in s["questions"]:
            if q["human"] is None:
                print(f"    Q{q['question_number']} {q['dimension']}: MISSING (gold={q['gold']})")
            elif not q["match"]:
                print(f"    Q{q['question_number']} {q['dimension']}: WRONG gold={q['gold']} human={q['human']}")


if __name__ == "__main__":
    main()

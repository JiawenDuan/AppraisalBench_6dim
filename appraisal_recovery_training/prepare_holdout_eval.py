#!/usr/bin/env python3
"""Materialize appraisal-recovery holdout data for the standard eval scripts."""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOLDOUT = (
    ROOT
    / "appraisal_recovery_training"
    / "data"
    / "appraisal_recovery_task2_splits"
    / "test_unfiltered.jsonl"
)
DEFAULT_OUTPUT = (
    ROOT / "appraisal_recovery_training" / "data" / "appraisal_recovery_holdout_eval"
)
DEFAULT_SCENARIOS = ROOT / "atypical" / "dialog" / "combined_scenarios.jsonl"
DEFAULT_DIALOGS = ROOT / "atypical" / "dialog" / "dialogs.jsonl"


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"{path}:{line_no}: invalid JSON") from exc
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_no}: expected JSON object")
            rows.append(row)
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def scenario_id(row: dict[str, Any]) -> str:
    sid = row.get("scenario_id", row.get("id"))
    if sid is None:
        return ""
    return str(sid)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--holdout-file", type=Path, default=DEFAULT_HOLDOUT)
    parser.add_argument("--source-scenarios", type=Path, default=DEFAULT_SCENARIOS)
    parser.add_argument("--source-dialogs", type=Path, default=DEFAULT_DIALOGS)
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    args.holdout_file = args.holdout_file.resolve()
    args.source_scenarios = args.source_scenarios.resolve()
    args.source_dialogs = args.source_dialogs.resolve()
    args.output_root = args.output_root.resolve()

    holdout_rows = read_jsonl(args.holdout_file)
    if not holdout_rows:
        raise SystemExit(f"No holdout rows in {args.holdout_file}")

    wanted_ids = list(dict.fromkeys(scenario_id(row) for row in holdout_rows))
    if any(not sid for sid in wanted_ids):
        raise SystemExit("Holdout rows contain missing scenario_id")
    wanted_set = set(wanted_ids)

    scenario_rows = [row for row in read_jsonl(args.source_scenarios) if scenario_id(row) in wanted_set]
    dialog_rows = [row for row in read_jsonl(args.source_dialogs) if scenario_id(row) in wanted_set]

    scenario_found = {scenario_id(row) for row in scenario_rows}
    dialog_found = {scenario_id(row) for row in dialog_rows}
    missing_scenarios = sorted(wanted_set - scenario_found)
    missing_dialogs = sorted(wanted_set - dialog_found)
    if missing_scenarios or missing_dialogs:
        details = {
            "missing_scenarios": missing_scenarios[:20],
            "missing_dialogs": missing_dialogs[:20],
            "missing_scenarios_count": len(missing_scenarios),
            "missing_dialogs_count": len(missing_dialogs),
        }
        raise SystemExit(json.dumps(details, ensure_ascii=False, indent=2))

    by_dim: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in holdout_rows:
        dim = str(row.get("appraisal_dimension", "")).strip()
        if not dim:
            raise SystemExit(f"Missing appraisal_dimension for {scenario_id(row)}")
        by_dim[dim].append(row)

    output_root = args.output_root
    write_jsonl(output_root / "scenarios.jsonl", scenario_rows)
    write_jsonl(output_root / "dialogs.jsonl", dialog_rows)
    for dim, rows in sorted(by_dim.items()):
        write_jsonl(output_root / "task24_question" / f"{dim}.jsonl", rows)

    summary = {
        "holdout_file": str(args.holdout_file.relative_to(ROOT)),
        "source_scenarios": str(args.source_scenarios.relative_to(ROOT)),
        "source_dialogs": str(args.source_dialogs.relative_to(ROOT)),
        "output_root": str(output_root.relative_to(ROOT)),
        "question_rows": len(holdout_rows),
        "unique_scenarios": len(wanted_set),
        "dimension_counts": dict(sorted(Counter(row["appraisal_dimension"] for row in holdout_rows).items())),
        "emotion_counts": dict(sorted(Counter(row["emotion"] for row in holdout_rows).items())),
    }
    (output_root / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

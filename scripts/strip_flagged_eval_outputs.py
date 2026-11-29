#!/usr/bin/env python3
"""Remove eval output rows for scenarios marked flagged=1 in scenarios.jsonl."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_REPO / "evaluator"))

from scenario_filter import load_flagged_scenario_ids, scenario_id_from_eval_record  # noqa: E402


def strip_file(path: Path, flagged_ids: frozenset[str], *, dry_run: bool) -> tuple[int, int]:
    if not path.is_file():
        return 0, 0
    kept: list[str] = []
    removed = 0
    with path.open(encoding="utf-8") as f:
        for line in f:
            raw = line.rstrip("\n")
            if not raw.strip():
                continue
            row = json.loads(raw)
            sid = scenario_id_from_eval_record(row)
            if sid and sid in flagged_ids:
                removed += 1
                continue
            kept.append(raw)
    before = len(kept) + removed
    if not dry_run and removed:
        path.write_text("\n".join(kept) + ("\n" if kept else ""), encoding="utf-8")
    return before, removed


EVAL_TASK_DIRS = frozenset(
    {"task1", "task2", "task3", "task4", "task3_oracle", "task4_oracle", "task5"}
)


def iter_eval_jsonls(root: Path):
    for task_dir in sorted(root.iterdir()):
        if not task_dir.is_dir() or task_dir.name not in EVAL_TASK_DIRS:
            continue
        for p in sorted(task_dir.glob("*.jsonl")):
            yield p
        for model_dir in sorted(task_dir.iterdir()):
            if model_dir.is_dir():
                for p in sorted(model_dir.glob("*.jsonl")):
                    yield p


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--scenarios",
        type=Path,
        default=_REPO / "output" / "seed2scenario" / "scenarios.jsonl",
    )
    p.add_argument(
        "--eval-root",
        type=Path,
        default=_REPO / "output" / "evaluation",
        help="Typical eval output root (default: output/evaluation).",
    )
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    flagged = load_flagged_scenario_ids(args.scenarios)
    if not flagged:
        print(f"No flagged=1 ids in {args.scenarios}; nothing to do.")
        return

    total_before = total_removed = files_changed = 0
    for path in iter_eval_jsonls(args.eval_root):
        before, removed = strip_file(path, flagged, dry_run=args.dry_run)
        if removed:
            files_changed += 1
            total_before += before
            total_removed += removed
            rel = path.relative_to(_REPO)
            print(f"{'[dry-run] ' if args.dry_run else ''}{rel}: {before} -> {before - removed} (-{removed})")

    print(
        f"Done. flagged_ids={len(flagged)} files_changed={files_changed} "
        f"rows_removed={total_removed} dry_run={args.dry_run}"
    )


if __name__ == "__main__":
    main()

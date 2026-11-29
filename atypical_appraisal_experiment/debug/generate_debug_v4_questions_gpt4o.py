#!/usr/bin/env python3
"""
Generate Task2/Task4 questions for dialog_v4 debug set.

Uses GPT-4o to generate distractor appraisal_expansion texts (NOT rule-based STATE_TEXT).
Wraps generate_missing_task24_questions_gpt4o.py with debug paths.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXPERIMENT = REPO / "atypical_appraisal_experiment"
GENERATOR = EXPERIMENT / "generate_missing_task24_questions_gpt4o.py"

DEFAULT_SCENARIOS = EXPERIMENT / "combined_scenarios_stratified_one_per_pair.jsonl"
DEFAULT_DIALOGS = EXPERIMENT / "debug" / "debug_dialog" / "dialog_v4.jsonl"
DEFAULT_OUTPUT = EXPERIMENT / "debug" / "debug_eval" / "task24_question_v4"
DIMENSIONS = [
    "attention",
    "certainty",
    "effort",
    "pleasantness",
    "responsibility_control",
    "circumstance",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenarios", type=Path, default=DEFAULT_SCENARIOS)
    parser.add_argument("--dialogs", type=Path, default=DEFAULT_DIALOGS)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--model", type=str, default="gpt-4o")
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="Delete existing dimension JSONL under output-dir before generating.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not GENERATOR.is_file():
        raise SystemExit(f"Missing generator script: {GENERATOR}")

    args.output_dir.mkdir(parents=True, exist_ok=True)
    if args.fresh:
        for dim in DIMENSIONS:
            path = args.output_dir / f"{dim}.jsonl"
            if path.exists():
                path.unlink()
        print(f"Cleared {args.output_dir}/*.jsonl", flush=True)

    cmd = [
        sys.executable,
        str(GENERATOR),
        "--scenarios",
        str(args.scenarios),
        "--dialogs",
        str(args.dialogs),
        "--output-dir",
        str(args.output_dir),
        "--workers",
        str(args.workers),
        "--model",
        args.model,
    ]
    print("GPT-4o question generation:", " ".join(cmd), flush=True)
    raise SystemExit(subprocess.call(cmd, cwd=REPO))


if __name__ == "__main__":
    main()

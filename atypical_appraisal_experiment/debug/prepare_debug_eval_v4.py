#!/usr/bin/env python3
"""
DEPRECATED for question creation: only patches dialog text into existing questions.

For dialog_v4, generate questions with GPT-4o distractors instead:
  conda run -n appbench python atypical_appraisal_experiment/debug/generate_debug_v4_questions_gpt4o.py --fresh

Do NOT use generate_task24_questions.py (rule-based STATE_TEXT distractors).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
EXPERIMENT = REPO / "atypical_appraisal_experiment"

ROLE_MAP = {
    "Experiencer": "Experiencer",
    "Responder": "Responder",
    "User": "Experiencer",
    "Assistant": "Responder",
}


def render_dialog(conversation: list) -> str:
    lines: list[str] = []
    for turn in conversation or []:
        if not isinstance(turn, dict):
            continue
        for role, text in turn.items():
            label = ROLE_MAP.get(role, role)
            lines.append(f"{label}: {text}")
    return "\n".join(lines)

DIMENSIONS = [
    "attention",
    "certainty",
    "effort",
    "pleasantness",
    "responsibility_control",
    "circumstance",
]


def load_dialog_text_by_id(dialog_path: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for line in dialog_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        sid = str(row.get("scenario_id", "")).strip()
        if sid:
            out[sid] = render_dialog(row.get("conversation", []))
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dialog-file",
        type=Path,
        default=EXPERIMENT / "debug" / "debug_dialog" / "dialog_v4.jsonl",
    )
    parser.add_argument(
        "--question-dir",
        type=Path,
        default=EXPERIMENT / "atypical_task24_question",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=EXPERIMENT / "debug" / "debug_eval" / "task24_question_v4",
    )
    args = parser.parse_args()

    dialog_by_id = load_dialog_text_by_id(args.dialog_file)
    target_ids = set(dialog_by_id)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    for dim in DIMENSIONS:
        src = args.question_dir / f"{dim}.jsonl"
        dst = args.output_dir / f"{dim}.jsonl"
        written = 0
        with dst.open("w", encoding="utf-8") as out_f:
            for line in src.read_text(encoding="utf-8").splitlines():
                if not line.strip():
                    continue
                row = json.loads(line)
                sid = str(row.get("scenario_id", "")).strip()
                if sid not in target_ids:
                    continue
                row["dialog"] = dialog_by_id[sid]
                out_f.write(json.dumps(row, ensure_ascii=False) + "\n")
                written += 1
        print(f"{dim}: {written} -> {dst}")

    print(f"dialog_ids={len(target_ids)} output_dir={args.output_dir}")


if __name__ == "__main__":
    main()

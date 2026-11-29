#!/usr/bin/env python3
"""Build appraisal-recovery splits and FastChat SFT datasets."""
from __future__ import annotations

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT / "appraisal_recovery_training"

TEACHERS = (
    "deepseek-chat",
    "deepseek-v4-pro",
    "gpt-4o",
    "GLM-5",
    "Kimi-K2.5",
    "MiniMax-M2.5",
    "qwen-plus",
    "qwen3-max",
)

INSTRUCTION = (
    "You infer the Experiencer's appraisal of an emotional situation from the dialogue. "
    "Answer only with the correct appraisal description."
)


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f"{path}:{line_no}: expected JSON object")
            rows.append(row)
    return rows


def write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def load_question_rows(question_dir: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in sorted(question_dir.glob("*.jsonl")):
        rows.extend(read_jsonl(path))
    return rows


def load_teacher_correct(eval_root: Path, teachers: tuple[str, ...]) -> dict[str, dict[tuple[str, str], bool]]:
    teacher_correct: dict[str, dict[tuple[str, str], bool]] = {}
    for teacher in teachers:
        by_key: dict[tuple[str, str], bool] = {}
        teacher_root = eval_root / teacher
        for path in sorted(teacher_root.glob("*.jsonl")):
            for row in read_jsonl(path):
                sample = row.get("sample")
                if not isinstance(sample, dict):
                    continue
                sid = str(sample.get("scenario_id", "")).strip()
                dim = str(sample.get("appraisal_dimension", "")).strip()
                if not sid or not dim:
                    continue
                choice = row.get("choice")
                is_correct = False
                if isinstance(choice, dict) and isinstance(choice.get("is_correct"), bool):
                    is_correct = bool(choice["is_correct"])
                by_key[(sid, dim)] = is_correct
        teacher_correct[teacher] = by_key
    return teacher_correct


def stratified_split(
    rows: list[dict[str, Any]],
    *,
    seed: int,
    test_ratio: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rng = random.Random(seed)
    strata: dict[tuple[str, str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = (
            str(row.get("appraisal_dimension", "")),
            str(row.get("emotion", "")),
            int(row.get("correct_value", -1)),
        )
        strata[key].append(row)

    train: list[dict[str, Any]] = []
    test: list[dict[str, Any]] = []
    for _, group in sorted(strata.items(), key=lambda item: item[0]):
        group = list(group)
        rng.shuffle(group)
        if len(group) <= 1:
            n_test = 0
        else:
            n_test = max(1, round(len(group) * test_ratio))
            n_test = min(n_test, len(group) - 1)
        test.extend(group[:n_test])
        train.extend(group[n_test:])

    train.sort(key=lambda r: (str(r["appraisal_dimension"]), str(r["emotion"]), str(r["scenario_id"])))
    test.sort(key=lambda r: (str(r["appraisal_dimension"]), str(r["emotion"]), str(r["scenario_id"])))
    return train, test


def add_teacher_votes(
    rows: list[dict[str, Any]],
    *,
    teacher_correct: dict[str, dict[tuple[str, str], bool]],
    threshold: int,
    teachers: tuple[str, ...],
) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        sid = str(row["scenario_id"])
        dim = str(row["appraisal_dimension"])
        key = (sid, dim)
        votes = {teacher: bool(teacher_correct.get(teacher, {}).get(key, False)) for teacher in teachers}
        correct_count = sum(1 for ok in votes.values() if ok)
        enriched = dict(row)
        enriched["sample_key"] = f"{sid}__{dim}"
        enriched["teacher_correct_count"] = correct_count
        enriched["teacher_threshold"] = threshold
        enriched["teacher_majority_5of8"] = correct_count >= threshold
        enriched["teacher_correct"] = votes
        out.append(enriched)
    return out


def summarize_split(
    *,
    source_question_dir: Path,
    source_eval_root: Path,
    seed: int,
    test_ratio: float,
    threshold: int,
    all_rows: list[dict[str, Any]],
    train_candidates: list[dict[str, Any]],
    train_majority: list[dict[str, Any]],
    test_rows: list[dict[str, Any]],
    files: dict[str, str],
) -> dict[str, Any]:
    def counts_by(rows: list[dict[str, Any]], key: str) -> dict[str, int]:
        return dict(sorted(Counter(str(row.get(key, "")) for row in rows).items()))

    def vote_dist(rows: list[dict[str, Any]]) -> dict[str, int]:
        return dict(sorted(Counter(str(row.get("teacher_correct_count", 0)) for row in rows).items()))

    buckets = {
        "all_unfiltered": all_rows,
        "train_candidates_unfiltered": train_candidates,
        "train_teacher_majority_5of8": train_majority,
        "test_unfiltered": test_rows,
    }
    return {
        "source_question_dir": str(source_question_dir.relative_to(ROOT)),
        "source_eval_root": str(source_eval_root.relative_to(ROOT)),
        "sample_unit": "(scenario_id, appraisal_dimension)",
        "stratify_by": ["appraisal_dimension", "emotion", "correct_value"],
        "seed": seed,
        "test_ratio": test_ratio,
        "teacher_threshold": threshold,
        "teacher_rule": f"teacher_correct_count >= {threshold} out of {len(TEACHERS)}",
        "teachers": list(TEACHERS),
        "counts": {name: len(rows) for name, rows in buckets.items()},
        "dimension_counts": {name: counts_by(rows, "appraisal_dimension") for name, rows in buckets.items()},
        "emotion_counts": {name: counts_by(rows, "emotion") for name, rows in buckets.items()},
        "correct_value_counts": {name: counts_by(rows, "correct_value") for name, rows in buckets.items()},
        "teacher_vote_distribution": {name: vote_dist(rows) for name, rows in buckets.items()},
        "files": files,
    }


def build_split(args: argparse.Namespace) -> None:
    question_dir = args.question_dir.resolve()
    eval_root = args.eval_root.resolve()
    output_dir = args.output_dir.resolve()
    threshold = args.teacher_threshold

    question_rows = load_question_rows(question_dir)
    teacher_correct = load_teacher_correct(eval_root, TEACHERS)
    all_rows = add_teacher_votes(
        question_rows,
        teacher_correct=teacher_correct,
        threshold=threshold,
        teachers=TEACHERS,
    )
    train_candidates, test_rows = stratified_split(all_rows, seed=args.seed, test_ratio=args.test_ratio)
    train_majority = [row for row in train_candidates if row["teacher_correct_count"] >= threshold]

    files = {
        "all_unfiltered": "all_unfiltered.jsonl",
        "train_candidates_unfiltered": "train_candidates_unfiltered.jsonl",
        "train_teacher_majority_5of8": "train_teacher_majority_5of8.jsonl",
        "test_unfiltered": "test_unfiltered.jsonl",
    }
    write_jsonl(output_dir / files["all_unfiltered"], all_rows)
    write_jsonl(output_dir / files["train_candidates_unfiltered"], train_candidates)
    write_jsonl(output_dir / files["train_teacher_majority_5of8"], train_majority)
    write_jsonl(output_dir / files["test_unfiltered"], test_rows)

    summary = summarize_split(
        source_question_dir=question_dir,
        source_eval_root=eval_root,
        seed=args.seed,
        test_ratio=args.test_ratio,
        threshold=threshold,
        all_rows=all_rows,
        train_candidates=train_candidates,
        train_majority=train_majority,
        test_rows=test_rows,
        files=files,
    )
    (output_dir / "split_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (output_dir / "README.md").write_text(
        "# Typical Appraisal Recovery Task2 Splits\n\n"
        "This directory contains the typical appraisal-level split for Appraisal Recovery Training.\n\n"
        f"- Source questions: `{summary['source_question_dir']}`\n"
        f"- Source teacher evaluations: `{summary['source_eval_root']}`\n"
        "- Sample unit: `(scenario_id, appraisal_dimension)`\n"
        "- Stratification: `appraisal_dimension, emotion, correct_value`\n"
        f"- Split seed: `{args.seed}`\n"
        f"- Teacher rule for SFT training data: `teacher_correct_count >= {threshold} out of {len(TEACHERS)}`\n\n"
        "## Files\n\n"
        f"- `all_unfiltered.jsonl`: all {len(all_rows)} appraisal-level Task2 items with teacher vote metadata.\n"
        f"- `train_candidates_unfiltered.jsonl`: unfiltered train side of the 80/20 split ({len(train_candidates)} items).\n"
        f"- `train_teacher_majority_5of8.jsonl`: SFT training candidates after applying the 5/8 teacher-majority rule within train ({len(train_majority)} items).\n"
        f"- `test_unfiltered.jsonl`: held-out test side of the split, intentionally unfiltered by teacher success ({len(test_rows)} items).\n"
        "- `split_summary.json`: counts, distributions, teacher list, and file metadata.\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def load_dialog_map(dialog_file: Path) -> dict[str, str]:
    dialogs: dict[str, str] = {}
    for row in read_jsonl(dialog_file):
        sid = str(row.get("scenario_id", "")).strip()
        if not sid:
            continue
        lines: list[str] = []
        for turn in row.get("conversation", []):
            if not isinstance(turn, dict):
                continue
            for role, content in turn.items():
                lines.append(f"{role}: {content}")
        dialogs[sid] = "\n".join(lines)
    return dialogs


def option_text(row: dict[str, Any]) -> str:
    opt = str(row.get("correct_option", "")).strip().upper()[:1]
    if opt not in {"A", "B", "C", "D"}:
        raise ValueError(f"Bad correct_option for {row.get('sample_key') or row.get('scenario_id')}: {opt!r}")
    text = str(row.get(f"option_{opt}", "")).strip()
    if not text:
        raise ValueError(f"Missing option_{opt} text for {row.get('sample_key') or row.get('scenario_id')}")
    return text


def target_text(row: dict[str, Any], *, target_format: str) -> str:
    opt = str(row.get("correct_option", "")).strip().upper()[:1]
    text = option_text(row)
    if target_format == "option_text":
        return text
    if target_format == "option_label_text":
        return f"{opt}. {text}"
    if target_format == "option_letter":
        return opt
    raise ValueError(f"Unknown target_format: {target_format}")


def format_options(row: dict[str, Any]) -> str:
    lines: list[str] = []
    for opt in ("A", "B", "C", "D"):
        text = str(row.get(f"option_{opt}", "")).strip()
        if not text:
            raise ValueError(f"Missing option_{opt} text for {row.get('sample_key') or row.get('scenario_id')}")
        lines.append(f"{opt}. {text}")
    return "\n".join(lines)


def make_sft_record(
    row: dict[str, Any],
    *,
    dialog_text: str,
    source_file: str,
    target_format: str,
) -> dict[str, Any]:
    sid = str(row["scenario_id"])
    dim = str(row["appraisal_dimension"])
    sample_key = str(row.get("sample_key") or f"{sid}__{dim}")
    prompt = (
        f"Dialogue:\n{dialog_text}\n\n"
        f"Appraisal dimension: {dim}\n"
        f"Question: {row['question_stem']}\n\n"
        f"{format_options(row)}\n\n"
        "Provide the correct appraisal description."
    )
    return {
        "id": sample_key,
        "instruction": INSTRUCTION,
        "conversations": [
            {"from": "human", "value": prompt},
            {"from": "gpt", "value": target_text(row, target_format=target_format)},
        ],
        "metadata": {
            "scenario_id": sid,
            "appraisal_dimension": dim,
            "emotion": row.get("emotion"),
            "correct_option": row.get("correct_option"),
            "correct_value": row.get("correct_value"),
            "teacher_correct_count": row.get("teacher_correct_count"),
            "source_file": source_file,
        },
    }


def build_sft(args: argparse.Namespace) -> None:
    output_dir = args.output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    records: list[dict[str, Any]] = []
    sources_summary: list[dict[str, Any]] = []
    source_specs = list(zip(args.split_file, args.dialog_file))
    for split_file, dialog_file in source_specs:
        split_file = split_file.resolve()
        dialog_file = dialog_file.resolve()
        dialogs = load_dialog_map(dialog_file)
        rows = read_jsonl(split_file)
        before = len(records)
        rel_source = str(split_file.relative_to(ROOT))
        for row in rows:
            sid = str(row.get("scenario_id", "")).strip()
            dialog_text = dialogs.get(sid)
            if dialog_text is None:
                raise SystemExit(f"Missing dialog for {sid} from {dialog_file}")
            records.append(
                make_sft_record(
                    row,
                    dialog_text=dialog_text,
                    source_file=rel_source,
                    target_format=args.target_format,
                )
            )
        sources_summary.append(
            {
                "source_split": rel_source,
                "source_dialogs": str(dialog_file.relative_to(ROOT)),
                "num_records": len(records) - before,
            }
        )

    output_json = output_dir / "train_dialog_question_to_appraisal.json"
    output_json.write_text(json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    summary = {
        "sources": sources_summary,
        "output": str(output_json.relative_to(ROOT)),
        "format": "FastChat conversation JSON array with one human turn and one gpt turn per item",
        "input_fields": [
            "dialogue",
            "appraisal_dimension",
            "question_stem",
            "option_A",
            "option_B",
            "option_C",
            "option_D",
        ],
        "excluded_from_input": [],
        "target_format": args.target_format,
        "target": {
            "option_text": "text of the gold option indicated by correct_option",
            "option_label_text": "correct_option plus text of the gold option, e.g. 'A. <option text>'",
            "option_letter": "correct_option letter only",
        }[args.target_format],
        "num_records": len(records),
    }
    (output_dir / "train_dialog_question_to_appraisal_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    split = sub.add_parser("build-split")
    split.add_argument("--question-dir", type=Path, default=ROOT / "output" / "evaluation" / "task2_question")
    split.add_argument("--eval-root", type=Path, default=ROOT / "output" / "evaluation" / "task2")
    split.add_argument(
        "--output-dir",
        type=Path,
        default=PROJECT_ROOT / "data" / "appraisal_recovery_typical_task2_splits",
    )
    split.add_argument("--seed", type=int, default=42)
    split.add_argument("--test-ratio", type=float, default=0.2)
    split.add_argument("--teacher-threshold", type=int, default=5)
    split.set_defaults(func=build_split)

    sft = sub.add_parser("build-sft")
    sft.add_argument("--split-file", type=Path, action="append", required=True)
    sft.add_argument("--dialog-file", type=Path, action="append", required=True)
    sft.add_argument("--output-dir", type=Path, required=True)
    sft.add_argument(
        "--target-format",
        choices=("option_text", "option_label_text", "option_letter"),
        default="option_text",
        help="GPT target format for SFT records (default: old option_text behavior).",
    )
    sft.set_defaults(func=build_sft)

    args = parser.parse_args()
    if args.command == "build-sft" and len(args.split_file) != len(args.dialog_file):
        parser.error("--split-file and --dialog-file must be provided the same number of times")
    return args


def main() -> None:
    args = parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

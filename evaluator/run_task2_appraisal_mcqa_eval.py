"""
Task 2: 4-option appraisal MCQA from dialog only; gold letter from question JSONL.

Each output line is one JSON object with nested blocks:
  sample — scenario_id, appraisal_dimension, emotion
  task — given_information (e.g. dialog-only), question (stem + A–D, same shape as in the prompt)
  choice — model letter, gold letter, is_correct
  model — raw_text (unparsed completion)
"""
from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path

from openai import APIConnectionError, APIError, BadRequestError

from dialog_roles import relabel_dialog_block
from data_utils import load_dialogs_jsonl
from model_utils import (
    EVAL_API_RETRY_CLASSES,
    call_evaluator_with_retries,
    default_eval_api_retries,
    default_eval_mcqa_max_tokens,
)
from scenario_filter import (
    filter_rows_by_scenario_id,
    filter_rows_with_dialog,
    load_existing_eval_scenario_ids,
    load_flagged_scenario_ids,
    log_flagged_filter,
    log_missing_dialog_filter,
)


def dialog_to_context_text(dialog_record: dict) -> str:
    """Format full multi-turn conversation (Experiencer/Responder labels as stored)."""
    lines: list[str] = []
    for turn in dialog_record.get("conversation", []):
        for role, content in turn.items():
            lines.append(f"{role}: {content}")
    return "\n".join(lines)


def load_dialog_text_by_scenario_id(path: str | Path) -> dict[str, str]:
    """Map scenario_id -> dialog block for Task2 prompt injection."""
    out: dict[str, str] = {}
    for record in load_dialogs_jsonl(path):
        sid = str(record.get("scenario_id", record.get("corpus_id", ""))).strip()
        if sid:
            out[sid] = dialog_to_context_text(record)
    return out


def format_full_question(row: dict) -> str:
    """Stem plus four options, aligned with the evaluator prompt layout (no dialogue)."""
    stem = str(row.get("question_stem", "")).strip()
    parts = [
        f"Question: {stem}",
        "",
        f"A. {row.get('option_A', '')}",
        f"B. {row.get('option_B', '')}",
        f"C. {row.get('option_C', '')}",
        f"D. {row.get('option_D', '')}",
    ]
    return "\n".join(parts)


def fill_prompt(template: str, row: dict, *, dialog_by_id: dict[str, str] | None = None) -> str:
    sid = str(row.get("scenario_id", "")).strip()
    if dialog_by_id is not None:
        if sid not in dialog_by_id:
            raise KeyError(f"No dialog for scenario_id={sid!r} in --dialog_file")
        dialog_text = relabel_dialog_block(dialog_by_id[sid])
    else:
        embedded = str(row.get("dialog", "")).strip()
        if not embedded:
            raise KeyError(f"No dialog for scenario_id={sid!r}: pass --dialog_file or embed dialog in question row")
        dialog_text = relabel_dialog_block(embedded)
    text = template.replace("{Dialogue}", dialog_text)
    text = text.replace("[DIMENSION-SPECIFIC QUESTION]", str(row.get("question_stem", "")))
    text = text.replace("{option A}", str(row.get("option_A", "")))
    text = text.replace("{option B}", str(row.get("option_B", "")))
    text = text.replace("{option C}", str(row.get("option_C", "")))
    text = text.replace("{option D}", str(row.get("option_D", "")))
    return text


def parse_option_letter(raw: str) -> str | None:
    """Return 'A'..'D' if parseable, else None."""
    t = (raw or "").strip()
    if not t:
        return None
    m = re.search(r"\b([ABCD])\b", t.upper())
    if m:
        return m.group(1)
    if len(t) == 1 and t.upper() in "ABCD":
        return t.upper()
    return None


def parse_allowed_values(raw: str) -> frozenset[int] | None:
    text = (raw or "").strip()
    if not text:
        return None
    return frozenset(int(part.strip()) for part in text.split(",") if part.strip())


def is_content_filter_error(exc: BaseException) -> bool:
    if not isinstance(exc, BadRequestError):
        return False
    message = str(exc).lower()
    return "content_filter" in message or "content management policy" in message


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--vllm_endpoint", type=str, default=None)
    p.add_argument("--eval_model", type=str, required=True)
    p.add_argument(
        "--eval_prompt",
        type=str,
        default="task2/given_dialog_infer_appraisal",
        help="Stem under evaluator/prompt, e.g. task2/given_dialog_infer_appraisal",
    )
    p.add_argument(
        "--question_file",
        type=str,
        required=True,
        help="JSONL under repo root (e.g. output/evaluation/task2_question/attention.jsonl)",
    )
    p.add_argument(
        "--dialog_file",
        type=str,
        default=None,
        help="Optional dialogs.jsonl under repo root; overrides embedded question row dialog by scenario_id.",
    )
    p.add_argument("--output_file", type=str, required=True)
    p.add_argument("--limit", type=int, default=None)
    p.add_argument("--offset", type=int, default=0, help="Skip first N question rows.")
    p.add_argument("--append", action="store_true", help="Append to output file instead of overwrite.")
    p.add_argument("--verbose", action="store_true")
    p.add_argument(
        "--api_retries",
        type=int,
        default=None,
        help="API attempts per question (default 2 = one retry; override with EVAL_API_RETRIES).",
    )
    p.add_argument(
        "--values",
        default="",
        help="Comma-separated correct_value filter (e.g. 0,3). Default: evaluate all rows.",
    )
    p.add_argument(
        "--skip_failed_after_retry",
        action="store_true",
        help="After all retries, write a placeholder line (model=null) and continue instead of exiting.",
    )
    p.add_argument(
        "--scenarios_file",
        type=str,
        default="output/seed2scenario/scenarios.jsonl",
        help="Scenarios JSONL used to skip flagged=1 rows (default: output/seed2scenario/scenarios.jsonl).",
    )
    p.add_argument(
        "--include_flagged",
        action="store_true",
        help="Include scenarios marked flagged=1 in --scenarios_file (default: skip them).",
    )
    return p.parse_args()


def resolve_eval_base_url(cli: str | None) -> str:
    """When --vllm_endpoint is missing or empty, match run_tasks/task2.sh openai default."""
    if cli is not None and str(cli).strip():
        return str(cli).strip()
    return (
        os.environ.get("OPENAI_BASE_URL")
        or os.environ.get("VLLM_BASE_URL")
        or "http://35.164.11.19:3887/v1"
    )


def main():
    args = parse_args()
    base_url = resolve_eval_base_url(args.vllm_endpoint)
    repo_root = Path(__file__).resolve().parent.parent
    prompt_path = repo_root / "evaluator" / "prompt" / f"{args.eval_prompt}.txt"
    question_path = repo_root / args.question_file
    output_path = repo_root / args.output_file
    output_path.parent.mkdir(parents=True, exist_ok=True)

    prompt_template = prompt_path.read_text(encoding="utf-8")
    dialog_by_id: dict[str, str] | None = None
    if args.dialog_file:
        dialog_path = repo_root / args.dialog_file
        dialog_by_id = load_dialog_text_by_scenario_id(dialog_path)
        print(f"Loaded {len(dialog_by_id)} dialogs from {dialog_path} (override question dialog)", flush=True)

    rows: list[dict] = []
    with question_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    allowed_values = parse_allowed_values(args.values)
    if allowed_values is not None:
        rows = [
            row
            for row in rows
            if int(row.get("correct_value", -1)) in allowed_values
        ]
    scenarios_path = repo_root / args.scenarios_file
    flagged_ids = load_flagged_scenario_ids(scenarios_path)
    if flagged_ids and not args.include_flagged:
        before = len(rows)
        rows = filter_rows_by_scenario_id(rows, flagged_ids)
        log_flagged_filter(flagged_ids, before, len(rows), label="questions")
    if dialog_by_id is not None:
        before = len(rows)
        rows = filter_rows_with_dialog(rows, dialog_by_id)
        log_missing_dialog_filter(before, len(rows))

    existing_ids: set[str] = set()
    if args.append:
        existing_ids = load_existing_eval_scenario_ids(output_path)
        if existing_ids:
            print(
                f"Resume mode: {len(existing_ids)} scenario_ids in output, will skip duplicates.",
                flush=True,
            )

    start_idx = max(0, args.offset)
    if args.append and args.offset:
        print(
            "Note: --append uses scenario_id in output for resume; --offset is ignored.",
            flush=True,
        )
        start_idx = 0
    if start_idx >= len(rows):
        print(f"Offset out of range: offset={start_idx}, total={len(rows)}", flush=True)
        return
    rows = rows[start_idx:]
    if args.limit is not None:
        rows = rows[: args.limit]

    n = len(rows)
    total_n = start_idx + n
    api_retries = args.api_retries if args.api_retries is not None else default_eval_api_retries()
    values_note = "all" if allowed_values is None else ",".join(str(v) for v in sorted(allowed_values))
    print(
        f"Loaded {n} questions (correct_value in {values_note}) from {question_path} -> {output_path}",
        flush=True,
    )
    print(f"API base_url={base_url} api_retries={api_retries}", flush=True)
    if api_retries > 1 or args.skip_failed_after_retry:
        print(
            f"skip_failed_after_retry={args.skip_failed_after_retry}",
            flush=True,
        )

    write_mode = "a" if args.append else "w"
    with output_path.open(write_mode, encoding="utf-8", buffering=1) as out_f:
        for i, row in enumerate(rows, start=start_idx):
            sid = str(row.get("scenario_id", "")).strip()
            if sid and sid in existing_ids:
                continue
            gold = str(row.get("correct_option", "")).strip().upper()[:1]
            if gold not in "ABCD":
                print(f"[warn] bad correct_option for row {i}, skipping", flush=True)
                continue

            prompt = fill_prompt(prompt_template, row, dialog_by_id=dialog_by_id)
            result = None
            last_exc: BaseException | None = None
            try:
                result = call_evaluator_with_retries(
                    prompt,
                    model=args.eval_model,
                    base_url=base_url,
                    max_tokens=default_eval_mcqa_max_tokens(),
                    api_retries=api_retries,
                )
            except ValueError:
                raise
            except EVAL_API_RETRY_CLASSES as exc:
                last_exc = exc

            if result is None:
                if args.skip_failed_after_retry:
                    if is_content_filter_error(last_exc):
                        error_code = "content_filter"
                        raw_text = ""
                    elif last_exc is not None:
                        error_code = "api_error"
                        raw_text = f"[skipped after {api_retries} failures: {last_exc!r}]"
                    else:
                        error_code = "api_error"
                        raw_text = f"[skipped: no response after {api_retries} attempts]"
                    print(
                        f"[warn] {row.get('scenario_id')}: {error_code}; wrote failure row",
                        flush=True,
                    )
                    pred = None
                else:
                    if isinstance(last_exc, APIConnectionError):
                        print(
                            "Connection refused or unreachable API. "
                            "Check OPENAI_API_KEY / run_tasks/.env and base URL.",
                            flush=True,
                        )
                    else:
                        print(
                            "API error after retries. "
                            "Pass --skip_failed_after_retry to record placeholders and continue.",
                            flush=True,
                        )
                    if last_exc is not None:
                        raise SystemExit(1) from last_exc
                    raise SystemExit(1)
            else:
                raw_text = result.text
                pred = parse_option_letter(raw_text)

            ok = pred is not None and pred == gold
            full_question = format_full_question(row)

            out = {
                "sample": {
                    "scenario_id": row.get("scenario_id"),
                    "appraisal_dimension": row.get("appraisal_dimension"),
                    "emotion": row.get("emotion"),
                    "correct_value": row.get("correct_value"),
                },
                "task": {
                    "given_information": "dialog",
                    "question": full_question,
                },
                "choice": {
                    "model": pred,
                    "gold": gold,
                    "is_correct": ok,
                },
                "model": {
                    "raw_text": raw_text,
                },
            }
            if result is None:
                out["error"] = error_code
                if last_exc is not None:
                    out["error_message"] = str(last_exc)
            out_f.write(json.dumps(out, ensure_ascii=False) + "\n")
            out_f.flush()
            if sid:
                existing_ids.add(sid)

            if args.verbose:
                print(
                    f"[{row.get('scenario_id')}] raw={raw_text!r} -> pred={pred} gold={gold} ok={ok}",
                    flush=True,
                )
            if (i + 1) % 20 == 0 or i == start_idx:
                print(f"  {i + 1}/{total_n}", flush=True)

    print("Done.", flush=True)


if __name__ == "__main__":
    main()

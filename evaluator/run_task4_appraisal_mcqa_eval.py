"""
Task 4: same 4-option appraisal MCQA as Task 2, but the prompt also includes the gold emotion label.

Each output line matches Task 2 structure except task.given_information is dialog_emotion.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

from openai import APIConnectionError, APIError

try:
    from openai import APITimeoutError, RateLimitError
except ImportError:  # pragma: no cover
    APITimeoutError = type(None)  # unused fallback; isinstance won't match real timeouts
    RateLimitError = type(None)

from dialog_roles import relabel_dialog_block
from data_utils import load_dialogs_jsonl
from model_utils import (
    EVAL_API_RETRY_CLASSES,
    EvaluatorResult,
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
    lines: list[str] = []
    for turn in dialog_record.get("conversation", []):
        for role, content in turn.items():
            lines.append(f"{role}: {content}")
    return "\n".join(lines)


def load_dialog_text_by_scenario_id(path: str | Path) -> dict[str, str]:
    out: dict[str, str] = {}
    for record in load_dialogs_jsonl(path):
        sid = str(record.get("scenario_id", record.get("corpus_id", ""))).strip()
        if sid:
            out[sid] = dialog_to_context_text(record)
    return out

_REPO_ROOT = Path(__file__).resolve().parent.parent
_SEED2_DIR = _REPO_ROOT / "seed2scenario"
if str(_SEED2_DIR) not in sys.path:
    sys.path.insert(0, str(_SEED2_DIR))
from appraisal_dimensions_static import DIM_META, DIMENSION_PROMPT_STATIC  # noqa: E402

TASK4_API_RETRY_CLASSES: tuple[type[BaseException], ...] = EVAL_API_RETRY_CLASSES

EMOTION_APPRAISAL_PROFILES: dict[str, str] = {
    "joy": (
        "Joy — Typical appraisal profile: Pleasantness is typically high: the event is experienced "
        "as pleasant. Certainty is typically relatively high: the Experiencer usually has a clear "
        "sense of what is happening. Effort is typically low: dealing with the situation does not "
        "usually require much mental or physical effort. Attention may be mildly engaged, with the "
        "Experiencer willing to keep attending to the event. Responsibility is usually modest rather "
        "than strongly self-focused. Control is usually modest rather than strongly centered on the "
        "Experiencer's own influence. Circumstance is typically low to modest: the event is not usually "
        "experienced as something fixed by circumstances that no one could have changed."
    ),
    "sadness": (
        "Sadness — Typical appraisal profile: Pleasantness is typically low: the event is experienced "
        "as unpleasant. Circumstance is typically high: the Experiencer often sees the event as something "
        "that could not have been changed, prevented, or influenced by anyone. Responsibility is typically "
        "low: the Experiencer does not usually see themselves as responsible for bringing about the situation. "
        "Control is typically low: the Experiencer often feels unable to influence what happened or how it "
        "unfolded. Certainty is usually near neutral: the situation is not strongly defined by either high "
        "certainty or high uncertainty. Attention may be somewhat muted or withdrawn. Effort is usually low "
        "to modest rather than strongly mobilizing."
    ),
    "anger": (
        "Anger — Typical appraisal profile: Pleasantness is typically low: the event is experienced as "
        "unpleasant. Certainty is typically relatively high: the Experiencer usually has a fairly clear "
        "sense of what happened. Effort is typically high: the situation often feels worked up, demanding, "
        "or mobilizing. Attention may be mildly engaged or fixed on the event. Responsibility is typically "
        "low from the Experiencer's own perspective: the Experiencer does not usually see themselves as "
        "the one responsible for bringing about the situation. Control is typically low or frustrated: the "
        "Experiencer often does not feel able to influence how the situation unfolded. Circumstance is "
        "typically low: the event is not usually experienced as something determined by unchangeable "
        "circumstances."
    ),
    "fear": (
        "Fear — Typical appraisal profile: Pleasantness is typically low: the event is experienced as "
        "unpleasant. Certainty is typically very low: the Experiencer often feels unsure about what is "
        "happening, what will happen next, or how the situation will turn out. Effort is typically high: "
        "the situation often requires mental or physical readiness, coping, or response. Responsibility is "
        "usually low from the Experiencer's own perspective. Control is usually low or diminished: the "
        "Experiencer often does not feel able to influence the situation. Circumstance is typically moderate "
        "to high: the event may feel shaped by conditions outside anyone's easy influence. Attention may be "
        "engaged, but it can vary depending on the specific situation."
    ),
    "disgust": (
        "Disgust — Typical appraisal profile: Pleasantness is typically low: the event is experienced as "
        "unpleasant. Certainty is typically relatively high: the Experiencer usually has a clear sense of "
        "what is happening. Attention is typically very low or avoidant: the Experiencer often wants to "
        "turn attention away from the event rather than devote further attention to it. Effort is usually "
        "near neutral to modest: the situation may feel aversive without necessarily requiring strong "
        "mental or physical effort to cope with it. Responsibility is usually low from the Experiencer's "
        "own perspective. Control is usually low or limited from the Experiencer's own perspective. "
        "Circumstance is typically low to modest."
    ),
    "shame": (
        "Shame — Typical appraisal profile: Pleasantness is typically low: the event is experienced as "
        "unpleasant. Responsibility is typically very high and self-focused: the Experiencer tends to see "
        "themselves as personally responsible for the situation. Control is typically high and self-focused: "
        "the Experiencer tends to see themselves as personally involved in how the situation came about or "
        "unfolded. Certainty is somewhat reduced: the situation may feel less clear or settled than in more "
        "certain emotions. Attention is usually low to modest and may be muted or avoidant. Effort is usually "
        "near neutral to mildly elevated. Circumstance is typically low to modest: the event is not usually "
        "experienced as fully determined by factors no one could have changed."
    ),
    "guilt": (
        "Guilt — Typical appraisal profile: Pleasantness is typically low: the event is experienced as "
        "unpleasant. Responsibility is typically very high and self-focused: the Experiencer tends to see "
        "themselves as personally responsible for the situation. Control is typically high and self-focused: "
        "the Experiencer tends to see themselves as personally involved in how the situation came about or "
        "unfolded. Certainty is usually near neutral to relatively clear: the Experiencer often has some sense "
        "of what happened. Attention is typically low or withdrawn, with the Experiencer less inclined to "
        "devote further attention to the event. Effort is usually near neutral. Circumstance is typically low "
        "to modest."
    ),
}

def format_emotion_appraisal_profile(raw_emotion: str | None) -> str:
    key = str(raw_emotion or "").strip().lower()
    if not key:
        raise ValueError("emotion label is missing; cannot fill {emotion_appraisal_profile}")
    if key not in EMOTION_APPRAISAL_PROFILES:
        allowed = ", ".join(sorted(EMOTION_APPRAISAL_PROFILES))
        raise ValueError(
            f"unknown emotion label {key!r} for appraisal profile (expected one of: {allowed})"
        )
    return EMOTION_APPRAISAL_PROFILES[key]


def format_appraisal_dimension_and_definition(row: dict) -> tuple[str, str]:
    """
    Display name + definition text for oracle placeholders {appraisal_dimension} /
    {appraisal_dimension_definition}, from seed2scenario/appraisal_dimensions_static.py.
    """
    raw = str(row.get("appraisal_dimension", "")).strip().lower()
    if not raw:
        raise ValueError(
            "appraisal_dimension is missing; cannot fill {appraisal_dimension} / "
            "{appraisal_dimension_definition}"
        )
    if raw not in DIM_META or raw not in DIMENSION_PROMPT_STATIC:
        allowed = ", ".join(sorted(DIM_META))
        raise ValueError(
            f"unknown appraisal_dimension {raw!r} (expected one of: {allowed})"
        )
    return (
        DIM_META[raw].output_name,
        DIMENSION_PROMPT_STATIC[raw].definition,
    )


def format_emotion_sentence(raw_emotion: str | None) -> str:
    """
    Natural English for the prompt: title-case emotion nouns; anger -> 'angry ...'.
    """
    e = str(raw_emotion or "").strip().lower()
    if not e:
        return "The Experiencer's emotion label is not provided."
    if e == "anger":
        return "The Experiencer is feeling angry about what happened."
    return f"The Experiencer is feeling {e.title()} towards the event."


def format_full_question(row: dict) -> str:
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


def fill_prompt(
    template: str,
    row: dict,
    *,
    dialog_by_id: dict[str, str] | None = None,
) -> str:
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
    emo = row.get("emotion")
    q_stem = str(row.get("question_stem", ""))
    text = template.replace("{Dialogue}", dialog_text)
    text = text.replace("{Emotion_sentence}", format_emotion_sentence(emo))
    if "{emotion_appraisal_profile}" in text:
        text = text.replace("{emotion_appraisal_profile}", format_emotion_appraisal_profile(emo))
    if "{appraisal_dimension}" in text or "{appraisal_dimension_definition}" in text:
        dim_disp, dim_def = format_appraisal_dimension_and_definition(row)
        text = text.replace("{appraisal_dimension}", dim_disp)
        text = text.replace("{appraisal_dimension_definition}", dim_def)
    text = text.replace("{dimension_specific_question}", q_stem)
    text = text.replace("[DIMENSION-SPECIFIC QUESTION]", q_stem)
    text = text.replace("{option A}", str(row.get("option_A", "")))
    text = text.replace("{option B}", str(row.get("option_B", "")))
    text = text.replace("{option C}", str(row.get("option_C", "")))
    text = text.replace("{option D}", str(row.get("option_D", "")))
    text = text.replace("{option_A}", str(row.get("option_A", "")))
    text = text.replace("{option_B}", str(row.get("option_B", "")))
    text = text.replace("{option_C}", str(row.get("option_C", "")))
    text = text.replace("{option_D}", str(row.get("option_D", "")))
    return text


def parse_option_letter(raw: str) -> str | None:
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


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--vllm_endpoint", type=str, default=None)
    p.add_argument("--eval_model", type=str, required=True)
    p.add_argument(
        "--eval_prompt",
        type=str,
        default="task4/given_dialog_emotion_infer_appraisal",
        help="Stem under evaluator/prompt, e.g. task4/given_dialog_emotion_infer_appraisal",
    )
    p.add_argument(
        "--question_file",
        type=str,
        required=True,
        help="JSONL under repo root (same format as task2_question, e.g. .../attention.jsonl)",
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
        help="Attempts per question (default 2 = one retry; override with EVAL_API_RETRIES).",
    )
    p.add_argument(
        "--skip_failed_after_retry",
        action="store_true",
        help="After all retries, write a placeholder line (model=null) and continue instead of exiting.",
    )
    p.add_argument(
        "--values",
        default="",
        help="Comma-separated correct_value filter (e.g. 0,3). Default: evaluate all rows.",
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
    values_note = "all" if allowed_values is None else ",".join(str(v) for v in sorted(allowed_values))
    print(
        f"Loaded {n} questions (correct_value in {values_note}) from {question_path} -> {output_path}",
        flush=True,
    )
    print(f"API base_url={base_url}", flush=True)
    api_retries = max(
        1,
        int(args.api_retries) if args.api_retries is not None else default_eval_api_retries(),
    )
    if api_retries > 1 or args.skip_failed_after_retry:
        print(
            f"api_retries={api_retries} skip_failed_after_retry={args.skip_failed_after_retry}",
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
            result: EvaluatorResult | None = None
            raw_text = ""
            last_exc: BaseException | None = None
            try:
                result = call_evaluator_with_retries(
                    prompt,
                    model=args.eval_model,
                    base_url=base_url,
                    max_tokens=default_eval_mcqa_max_tokens(),
                    api_retries=api_retries,
                    on_retry=lambda attempt, total, exc: print(
                        f"[warn] {row.get('scenario_id')} API error ({attempt}/{total}): {exc}",
                        flush=True,
                    ),
                )
            except ValueError:
                raise
            except TASK4_API_RETRY_CLASSES as e:
                last_exc = e
            if result is None:
                if args.skip_failed_after_retry:
                    if last_exc is not None:
                        raw_text = f"[skipped after {api_retries} failures: {last_exc!r}]"
                    else:
                        raw_text = f"[skipped: no response after {api_retries} attempts]"
                else:
                    print(
                        "Connection refused or unreachable API, or API error after retries. "
                        "Check OPENAI_API_KEY / run_tasks/.env and base URL, "
                        "or pass --skip_failed_after_retry to record placeholders.",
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
                },
                "task": {
                    "given_information": "dialog_emotion",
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

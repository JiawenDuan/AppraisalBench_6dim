"""
Task 1: emotion-only eval from dialog; gold label from scenarios.jsonl.

Each output line:
  sample_id, given_information ("dialog"), predicted_emotion, golden_emotion, prediction (bool)
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import re
from pathlib import Path

from openai import APIConnectionError, BadRequestError

from data_utils import load_dialogs_jsonl
from model_utils import call_evaluator_with_retries, default_eval_api_retries
from scenario_filter import (
    load_flagged_scenario_ids,
    log_flagged_filter,
    should_skip_flagged,
)

EMOTION_LABELS = (
    "anger",
    "disgust",
    "fear",
    "guilt",
    "joy",
    "sadness",
    "shame",
)


def is_content_filter_error(exc: BadRequestError) -> bool:
    message = str(exc).lower()
    return "content_filter" in message or "content management policy" in message


def load_scenarios_emotions(path: str | Path) -> dict[str, str]:
    """Map scenario id -> emotion string (as stored, usually lowercase)."""
    path = Path(path)
    out: dict[str, str] = {}
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            sid = str(row.get("id", ""))
            em = row.get("emotion")
            if sid and em is not None:
                out[sid] = str(em).strip()
    return out


def load_existing_sample_ids(path: str | Path) -> set[str]:
    """Read existing output jsonl and collect sample_id for resume skipping."""
    path = Path(path)
    done: set[str] = set()
    if not path.exists():
        return done
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            sample_id = row.get("sample_id")
            if sample_id is not None:
                done.add(str(sample_id))
    return done


def normalize_golden_emotion(gold: str) -> str:
    return gold.strip().lower()


def dialog_to_context_text(dialog_record: dict) -> str:
    """Format full multi-turn conversation for the prompt."""
    lines: list[str] = []
    for turn in dialog_record.get("conversation", []):
        for role, content in turn.items():
            lines.append(f"{role}: {content}")
    return "\n".join(lines)


def parse_predicted_emotion(raw: str) -> str | None:
    """
    Map free-form model output to one canonical label in EMOTION_LABELS (lowercase), or None.
    """
    t = (raw or "").strip()
    if not t:
        return None
    simple = t.lower().rstrip(".")
    if simple in EMOTION_LABELS:
        return simple
    for label in EMOTION_LABELS:
        if re.search(rf"\b{re.escape(label)}\b", simple):
            return label
    return None


def emotion_prediction_correct(predicted: str | None, golden_emotion: str) -> bool:
    """True iff parsed prediction matches gold (case-insensitive)."""
    gold = normalize_golden_emotion(golden_emotion)
    if not gold or predicted is None:
        return False
    return predicted == gold


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--vllm_endpoint", type=str, default=None)
    p.add_argument("--eval_model", type=str, required=True)
    p.add_argument(
        "--eval_prompt",
        type=str,
        default="task1/eval_emotion_base",
        help="Path stem under evaluator/prompt, e.g. task1/eval_emotion_base (uses {context_text})",
    )
    p.add_argument(
        "--dialog_file",
        type=str,
        default="output/dialog/gpt4o/dialog.jsonl",
    )
    p.add_argument(
        "--scenarios_file",
        type=str,
        default="output/seed2scenario/scenarios.jsonl",
    )
    p.add_argument("--output_file", type=str, required=True)
    p.add_argument("--limit", type=int, default=None)
    p.add_argument(
        "--offset",
        type=int,
        default=0,
        help="Skip first N dialog rows. Ignored when --append (resume uses sample_id in output).",
    )
    p.add_argument(
        "--append",
        action="store_true",
        help="Append to output file. Resume skips sample_ids already present in that file.",
    )
    p.add_argument("--verbose", action="store_true")
    p.add_argument("--workers", type=int, default=1, help="Concurrent evaluator calls.")
    p.add_argument(
        "--api_retries",
        type=int,
        default=None,
        help="API attempts per sample (default 2 = one retry; override with EVAL_API_RETRIES).",
    )
    p.add_argument(
        "--skip_failed_after_retry",
        action="store_true",
        help="Write an error row and continue when an API request fails after retries.",
    )
    p.add_argument(
        "--include_flagged",
        action="store_true",
        help="Include scenarios marked flagged=1 in --scenarios_file (default: skip them).",
    )
    return p.parse_args()


def main():
    args = parse_args()
    repo_root = Path(__file__).resolve().parent.parent
    prompt_path = repo_root / "evaluator" / "prompt" / f"{args.eval_prompt}.txt"
    dialog_path = repo_root / args.dialog_file
    scenarios_path = repo_root / args.scenarios_file
    output_path = repo_root / args.output_file
    output_path.parent.mkdir(parents=True, exist_ok=True)

    prompt_template = prompt_path.read_text(encoding="utf-8")
    dialogs_all = load_dialogs_jsonl(dialog_path)
    gold_by_id = load_scenarios_emotions(scenarios_path)
    flagged_ids = load_flagged_scenario_ids(scenarios_path)
    if flagged_ids and not args.include_flagged:
        before = len(dialogs_all)
        dialogs_all = [
            d
            for d in dialogs_all
            if not should_skip_flagged(
                str(d.get("scenario_id", d.get("corpus_id", ""))).strip(),
                flagged_ids,
            )
        ]
        log_flagged_filter(flagged_ids, before, len(dialogs_all), label="dialogs")

    existing_ids: set[str] = set()
    if args.append:
        existing_ids = load_existing_sample_ids(output_path)

    start_idx = 0
    if args.append:
        if args.offset:
            print(
                "Note: --append ignores --offset; resume uses sample_id in output only.",
                flush=True,
            )
        dialogs = dialogs_all
    else:
        start_idx = max(0, args.offset)
        if start_idx >= len(dialogs_all):
            print(f"Offset out of range: offset={start_idx}, total={len(dialogs_all)}", flush=True)
            return
        dialogs = dialogs_all[start_idx:]
    if args.limit is not None:
        dialogs = dialogs[: args.limit]

    n = len(dialogs)
    workers = max(1, args.workers)
    print(
        f"Loaded {n} dialogs, {len(gold_by_id)} scenarios -> {output_path} "
        f"(workers={workers})",
        flush=True,
    )
    if existing_ids:
        print(
            f"Resume mode: found {len(existing_ids)} existing sample_ids, will skip duplicates.",
            flush=True,
        )

    candidates: list[tuple[int, dict, str, str]] = []
    for i, record in enumerate(dialogs, start=start_idx):
        sample_id = str(record.get("scenario_id", record.get("corpus_id", str(i))))
        if sample_id in existing_ids:
            continue
        golden = gold_by_id.get(sample_id)
        if golden is None:
            print(f"[warn] no scenario for sample_id={sample_id}, skipping", flush=True)
            continue
        candidates.append((i, record, sample_id, golden))

    api_retries = args.api_retries if args.api_retries is not None else default_eval_api_retries()

    def evaluate_one(item: tuple[int, dict, str, str]) -> tuple[int, str, dict, str | None]:
        i, record, sample_id, golden = item
        prompt = prompt_template.replace("{context_text}", dialog_to_context_text(record))
        try:
            result = call_evaluator_with_retries(
                prompt,
                model=args.eval_model,
                base_url=args.vllm_endpoint,
                max_tokens=None,
                api_retries=api_retries,
            )
        except APIConnectionError as e:
            print(
                "Connection refused or unreachable API. "
                "Check OPENAI_API_KEY / run_tasks/.env and base URL, or start local vLLM.",
                flush=True,
            )
            raise SystemExit(1) from e
        except BadRequestError as e:
            message = str(e)
            if not args.skip_failed_after_retry or not is_content_filter_error(e):
                raise
            out = {
                "sample_id": sample_id,
                "given_information": "dialog",
                "predicted_emotion": "ERROR_content_filter",
                "golden_emotion": golden,
                "prediction": False,
                "error": "content_filter",
                "error_message": message,
            }
            return i, sample_id, out, f"[warn] {sample_id}: content_filter; wrote failure row"

        parsed = parse_predicted_emotion(result.text)
        pred_ok = emotion_prediction_correct(parsed, golden)
        display_pred = parsed if parsed is not None else result.text
        out = {
            "sample_id": sample_id,
            "given_information": "dialog",
            "predicted_emotion": display_pred,
            "golden_emotion": golden,
            "prediction": pred_ok,
        }
        verbose_msg = None
        if args.verbose:
            verbose_msg = f"[{sample_id}] raw={result.text!r} -> pred={display_pred} gold={golden} ok={pred_ok}"
        return i, sample_id, out, verbose_msg

    # Line-buffered + flush each row so output file is visible while the run is in progress.
    write_mode = "a" if args.append else "w"
    newly_written = 0
    with output_path.open(write_mode, encoding="utf-8", buffering=1) as f:
        if workers == 1:
            result_iter = (evaluate_one(item) for item in candidates)
            for i, sample_id, out, message in result_iter:
                f.write(json.dumps(out, ensure_ascii=False) + "\n")
                f.flush()
                existing_ids.add(sample_id)
                newly_written += 1
                if message:
                    print(message, flush=True)
                if newly_written % 20 == 0 or newly_written == 1:
                    print(f"  wrote {newly_written} new this run (~dialog order #{i + 1}/{len(dialogs_all)})", flush=True)
        else:
            with ThreadPoolExecutor(max_workers=workers) as executor:
                futures = [executor.submit(evaluate_one, item) for item in candidates]
                for future in as_completed(futures):
                    i, sample_id, out, message = future.result()
                    if sample_id in existing_ids:
                        continue
                    f.write(json.dumps(out, ensure_ascii=False) + "\n")
                    f.flush()
                    existing_ids.add(sample_id)
                    newly_written += 1
                    if message:
                        print(message, flush=True)
                    if newly_written % 20 == 0 or newly_written == 1:
                        print(
                            f"  wrote {newly_written} new this run (~dialog order #{i + 1}/{len(dialogs_all)})",
                            flush=True,
                        )

    print("Done.", flush=True)


if __name__ == "__main__":
    main()

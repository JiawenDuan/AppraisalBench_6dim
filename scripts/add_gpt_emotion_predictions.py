#!/usr/bin/env python3
"""
Fill column `gpt_prediction` on corpus TSV(s) using GPT-4o (OpenAI-compatible API).

Loads API settings from run_tasks/.env (OPENAI_API_KEY, OPENAI_BASE_URL).
Caches predictions by Sentence_id under output/corpus_gpt_predictions_cache.json for resume.

Example (use the appbench conda env — it has the OpenAI SDK):

  conda activate appbench
  python scripts/add_gpt_emotion_predictions.py \\
    --inputs emotion_appraisal_corpus_by_prior_emotion/*.tsv \\
    --model gpt-4o

  # Default is 10 concurrent API calls; use --workers 1 to go sequential (+ --sleep for throttling).

One-shot without activating:

  conda run -n appbench python scripts/add_gpt_emotion_predictions.py --model gpt-4o
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import re
import sys
import time
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from openai import APIConnectionError, APIError, OpenAI, RateLimitError

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_INPUT_DIR = REPO_ROOT / "emotion_appraisal_corpus_by_prior_emotion"
DEFAULT_CACHE = REPO_ROOT / "output" / "corpus_gpt_predictions_cache.json"

EMOTIONS = (
    "Anger",
    "Disgust",
    "Fear",
    "Guilt",
    "Joy",
    "Sadness",
    "Shame",
)


def load_env_file(path: Path) -> None:
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip("\"'")
        if key and key not in os.environ:
            os.environ[key] = value


def emotion_prompt(sentence: str) -> str:
    labels = ", ".join(EMOTIONS)
    return (
        "You are labeling the emotion most likely expressed in a short first-person vignette. "
        'The text may use a placeholder such as "I felt ..." where the emotion word is omitted; '
        "infer the most likely emotion from the situation described.\n\n"
        f"Choose exactly ONE label from this list (use the exact capitalization and spelling):\n{labels}\n\n"
        f"Text:\n{sentence}\n\n"
        "Reply with only that single label and nothing else (no punctuation, no explanation)."
    )


def normalize_prediction(raw: str) -> str | None:
    text = unicodedata.normalize("NFKC", (raw or "").strip())
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        # strip wrapping quotes or trailing period
        line = line.strip("\"'").rstrip(".").strip()
        if not line:
            continue
        for emo in EMOTIONS:
            if line.lower() == emo.lower():
                return emo
        # tolerate "Label: Joy" or "**Joy**"
        m = re.search(
            r"\b(" + "|".join(re.escape(e) for e in EMOTIONS) + r")\b",
            line,
            flags=re.IGNORECASE,
        )
        if m:
            for emo in EMOTIONS:
                if emo.lower() == m.group(1).lower():
                    return emo
    return None


def load_cache(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    out: dict[str, str] = {}
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(k, str) and isinstance(v, str):
                nk = normalize_prediction(v)
                if nk:
                    out[k] = nk
    return out


def save_cache(path: Path, cache: dict[str, str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cache, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def predict_one(
    client: OpenAI,
    model: str,
    sentence: str,
    *,
    max_retries: int = 5,
    sleep_s: float = 1.5,
) -> str:
    prompt = emotion_prompt(sentence)
    last_err: BaseException | None = None
    for attempt in range(max_retries):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=32,
            )
            content = resp.choices[0].message.content or ""
            label = normalize_prediction(content)
            if label:
                return label
        except RateLimitError as e:
            last_err = e
            time.sleep(sleep_s * (attempt + 1))
        except APIConnectionError as e:
            last_err = e
            time.sleep(sleep_s * (attempt + 1))
        except APIError as e:
            last_err = e
            # do not spin on likely hard errors
            if getattr(e, "status_code", None) in (400, 401, 403):
                raise
            time.sleep(sleep_s * (attempt + 1))
    raise RuntimeError(f"Failed to get valid emotion label after retries: {last_err}")


def read_tsv_rows(path: Path) -> tuple[list[str], list[list[str]]]:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f, delimiter="\t")
        rows = list(reader)
    if not rows:
        return [], []
    header = rows[0]
    body = rows[1:]
    return header, body


def write_tsv(path: Path, header: list[str], body: list[list[str]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, delimiter="\t", lineterminator="\n")
        w.writerow(header)
        w.writerows(body)


def collect_sentence_jobs(
    input_paths: list[Path],
) -> dict[str, str]:
    """Sentence_id -> Sentence text (last file wins if duplicate, should be identical)."""
    by_id: dict[str, str] = {}
    for p in input_paths:
        header, body = read_tsv_rows(p)
        if "Sentence_id" not in header or "Sentence" not in header:
            raise ValueError(f"Missing Sentence_id or Sentence column in {p}")
        i_id = header.index("Sentence_id")
        i_sent = header.index("Sentence")
        for row in body:
            if len(row) <= max(i_id, i_sent):
                continue
            sid = row[i_id].strip()
            if sid:
                by_id[sid] = row[i_sent]
    return by_id


def ensure_gpt_column(header: list[str]) -> tuple[list[str], int | None]:
    if "gpt_prediction" in header:
        return header, header.index("gpt_prediction")
    return header + ["gpt_prediction"], None


def apply_predictions_to_file(
    path: Path,
    preds_by_id: dict[str, str],
    *,
    update_existing: bool,
) -> int:
    header, body = read_tsv_rows(path)
    header, existing_idx = ensure_gpt_column(header)
    i_id = header.index("Sentence_id")
    gpt_idx = existing_idx if existing_idx is not None else len(header) - 1
    changed = 0
    new_body: list[list[str]] = []
    for row in body:
        row = list(row)
        while len(row) < len(header):
            row.append("")
        sid = row[i_id].strip() if len(row) > i_id else ""
        pred = preds_by_id.get(sid, "")
        if existing_idx is not None and not update_existing and row[gpt_idx].strip():
            new_body.append(row)
            continue
        row[gpt_idx] = pred
        changed += 1
        new_body.append(row)
    write_tsv(path, header, new_body)
    return changed


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Add gpt_prediction column via GPT-4o.")
    p.add_argument(
        "--inputs",
        nargs="*",
        type=Path,
        default=None,
        help="TSV paths (default: all .tsv in emotion_appraisal_corpus_by_prior_emotion/)",
    )
    p.add_argument("--model", type=str, default="gpt-4o", help="Chat model name at the API.")
    p.add_argument(
        "--env-file",
        type=Path,
        default=REPO_ROOT / "run_tasks" / ".env",
        help="Env file with OPENAI_API_KEY and OPENAI_BASE_URL",
    )
    p.add_argument("--cache", type=Path, default=DEFAULT_CACHE, help="JSON cache path.")
    p.add_argument(
        "--limit",
        type=int,
        default=0,
        help="If >0, only request labels for this many new Sentence_ids (for testing).",
    )
    p.add_argument(
        "--sleep",
        type=float,
        default=0.0,
        help="Seconds to sleep between API calls (only when --workers 1).",
    )
    p.add_argument(
        "--workers",
        type=int,
        default=10,
        help="Concurrent API requests (thread pool). Use 1 for fully sequential calls.",
    )
    p.add_argument(
        "--update-existing",
        action="store_true",
        help="Overwrite non-empty gpt_prediction cells instead of skipping them.",
    )
    return p.parse_args()


def main() -> None:
    args = parse_args()
    load_env_file(args.env_file)

    api_key = os.environ.get("OPENAI_API_KEY")
    base_url = (os.environ.get("OPENAI_BASE_URL") or "").strip().rstrip("/")
    if not api_key:
        print("OPENAI_API_KEY missing after loading --env-file.", file=sys.stderr)
        sys.exit(1)
    if not base_url:
        base_url = "https://api.openai.com/v1"
    client = OpenAI(api_key=api_key, base_url=base_url, timeout=120.0)

    if args.inputs:
        input_paths = [Path(x).resolve() for x in args.inputs]
    else:
        input_paths = sorted(DEFAULT_INPUT_DIR.glob("*.tsv"))
    if not input_paths:
        print("No input TSV files.", file=sys.stderr)
        sys.exit(1)

    id_to_sentence = collect_sentence_jobs(input_paths)
    cache = load_cache(args.cache)
    already = sum(1 for sid in id_to_sentence if sid in cache)

    need = [sid for sid in id_to_sentence if sid not in cache]
    if args.limit > 0:
        need = need[: args.limit]

    print(f"Inputs: {len(input_paths)} file(s), unique Sentence_id: {len(id_to_sentence)}")
    print(
        f"Already in cache (for these inputs): {already}, new API calls this run: {len(need)} "
        f"(workers={max(1, args.workers)})"
    )

    if need:
        if args.workers <= 1:
            for i, sid in enumerate(need, 1):
                sentence = id_to_sentence[sid]
                label = predict_one(client, args.model, sentence)
                cache[sid] = label
                if i % 20 == 0 or i == len(need):
                    save_cache(args.cache, cache)
                    print(f"  labeled {i}/{len(need)} (latest id {sid} -> {label})")
                else:
                    print(f"  {sid} -> {label}")
                if args.sleep > 0:
                    time.sleep(args.sleep)
        else:
            max_w = min(max(1, args.workers), len(need))

            def _job(sid: str) -> tuple[str, str]:
                return sid, predict_one(client, args.model, id_to_sentence[sid])

            done = 0
            with ThreadPoolExecutor(max_workers=max_w) as ex:
                futs = [ex.submit(_job, sid) for sid in need]
                for fut in as_completed(futs):
                    sid, label = fut.result()
                    cache[sid] = label
                    done += 1
                    if done % 20 == 0 or done == len(need):
                        save_cache(args.cache, cache)
                        print(f"  labeled {done}/{len(need)} (latest id {sid} -> {label})")
        save_cache(args.cache, cache)

    merged = {**cache}
    missing = [sid for sid in id_to_sentence if sid not in merged]
    if missing:
        print(f"Warning: {len(missing)} Sentence_id still missing predictions; files will get empty gpt_prediction.", file=sys.stderr)

    for path in input_paths:
        n = apply_predictions_to_file(path, merged, update_existing=args.update_existing)
        print(f"Wrote {path} (rows touched: {n})")


if __name__ == "__main__":
    main()

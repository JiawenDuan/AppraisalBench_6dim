#!/usr/bin/env python3
"""Sample 400 core-9 pair scenarios and regenerate with latest atypical prompts."""

from __future__ import annotations

import argparse
import json
import os
import random
import sys
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO_ROOT / "atypical_appraisal_experiment"
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from generate_selected_scenarios_concurrent import (  # noqa: E402
    append_jsonl,
    existing_ids,
    generate_one,
    get_thread_client,
    read_jsonl,
)
import run_seed2scenario as rs  # noqa: E402
from appraisal_dimensions_static import DIM_ORDER  # noqa: E402

# Experiment set: all 6 source × 6 target emotions covered (9 pair-types).
CORE9_PAIRS: set[tuple[str, str]] = {
    ("anger", "fear"),
    ("anger", "sadness"),
    ("anger", "guilt"),
    ("fear", "anger"),
    ("sadness", "anger"),
    ("joy", "disgust"),
    ("guilt", "sadness"),
    ("shame", "sadness"),
    ("sadness", "shame"),
}

DEFAULT_COMBINED = EXPERIMENT / "combined_scenarios.jsonl"
DEFAULT_OUT_DIR = EXPERIMENT / "output" / "core9_400_regen"
DEFAULT_MANIFEST = DEFAULT_OUT_DIR / "sample_manifest.jsonl"


def resolve_seed_path(source_file: str) -> Path:
    name = Path(source_file).name
    for candidate in (
        EXPERIMENT / "1d" / "seeds" / name,
        EXPERIMENT / "2d" / "seed" / name,
        REPO_ROOT / source_file,
        REPO_ROOT / source_file.replace("atypical_appraisal_framing/", "atypical_appraisal_experiment/"),
    ):
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"Cannot resolve seed file from source_file={source_file!r}")


def filter_core9(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for row in rows:
        src = str(row.get("source_emotion", "")).strip().lower()
        tgt = str(row.get("emotion", "")).strip().lower()
        if (src, tgt) in CORE9_PAIRS:
            out.append(row)
    return out


def stratified_sample(
    rows: list[dict[str, Any]],
    n: int,
    seed: int,
) -> list[dict[str, Any]]:
    """Sample n rows; use all rows from small pair buckets first, then fill randomly."""
    if n > len(rows):
        raise ValueError(f"Requested {n} samples but only {len(rows)} core9 rows available.")

    rng = random.Random(seed)
    by_pair: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = (
            str(row.get("source_emotion", "")).strip().lower(),
            str(row.get("emotion", "")).strip().lower(),
        )
        by_pair[key].append(row)

    chosen: list[dict[str, Any]] = []
    # Take all from pairs with <= floor(n/9) or natural small counts
    per_pair_target = n // len(CORE9_PAIRS)
    remainder: list[dict[str, Any]] = []
    for pair in sorted(CORE9_PAIRS):
        bucket = by_pair.get(pair, [])
        rng.shuffle(bucket)
        take = min(len(bucket), per_pair_target)
        chosen.extend(bucket[:take])
        remainder.extend(bucket[take:])

    rng.shuffle(remainder)
    need = n - len(chosen)
    if need > 0:
        chosen.extend(remainder[:need])

    if len(chosen) < n:
        extra_pool = [r for r in rows if r not in chosen]
        rng.shuffle(extra_pool)
        chosen.extend(extra_pool[: n - len(chosen)])

    rng.shuffle(chosen)
    return chosen[:n]


def write_manifest(rows: list[dict[str, Any]], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            manifest = {
                "id": row["id"],
                "source_sampleid": row.get("source_sampleid"),
                "source_emotion": row.get("source_emotion"),
                "emotion": row.get("emotion"),
                "source_file": row.get("source_file"),
                "source_index": row.get("source_index"),
            }
            f.write(json.dumps(manifest, ensure_ascii=False) + "\n")


def load_tasks(manifest_rows: list[dict[str, Any]], shared: dict[str, Any]) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    for row in manifest_rows:
        record_id = str(row.get("id", "")).strip()
        source_file = str(row.get("source_file", "")).strip()
        source_index = int(row.get("source_index", 0))
        if not record_id or not source_file:
            raise ValueError(f"Missing id/source_file in manifest row: {row}")

        seed_path = resolve_seed_path(source_file)
        seed_rows = read_jsonl(seed_path)
        if source_index < 0 or source_index >= len(seed_rows):
            raise IndexError(f"{record_id}: source_index={source_index} out of range for {seed_path}")
        seed_row = seed_rows[source_index]
        expected_id = f"{seed_row['sampleid']}__to_{str(seed_row['target emotion']).strip().lower()}"
        if expected_id != record_id:
            raise ValueError(
                f"{record_id}: seed at index {source_index} yields {expected_id}, not {record_id}"
            )

        tasks.append(
            {
                "category": seed_path.stem,
                "seed_file": seed_path,
                "seed_row": seed_row,
                "index": source_index,
                "expected_id": record_id,
                **shared,
            }
        )
    return tasks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--combined", type=Path, default=DEFAULT_COMBINED)
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--count", type=int, default=400)
    parser.add_argument("--sample-seed", type=int, default=42)
    parser.add_argument("--provider", choices=("openai", "bailian", "auto"), default="openai")
    parser.add_argument("--model", default="gpt-4o")
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--fresh", action="store_true")
    parser.add_argument(
        "--sample-only",
        action="store_true",
        help="Only write sample_manifest.jsonl; do not call the API.",
    )
    args = parser.parse_args()

    for path_attr in ("combined", "manifest", "out_dir"):
        path = getattr(args, path_attr)
        if not path.is_absolute():
            setattr(args, path_attr, REPO_ROOT / path)

    all_rows = read_jsonl(args.combined)
    core9 = filter_core9(all_rows)
    print(f"combined total={len(all_rows)} core9={len(core9)} target_sample={args.count}", flush=True)

    sampled = stratified_sample(core9, args.count, args.sample_seed)
    write_manifest(sampled, args.manifest)
    print(f"wrote manifest n={len(sampled)} -> {args.manifest}", flush=True)

    from collections import Counter

    pair_counts = Counter(
        (r.get("source_emotion"), r.get("emotion")) for r in sampled
    )
    for (src, tgt), c in sorted(pair_counts.items(), key=lambda x: (-x[1], x[0])):
        print(f"  {src} -> {tgt}: {c}", flush=True)

    if args.sample_only:
        return

    args.out_dir.mkdir(parents=True, exist_ok=True)
    if args.model:
        os.environ["SEED2SCENARIO_MODEL"] = args.model
    rs.API_KEY, rs.BASE_URL, rs.MODEL, rs.REASONING_EFFORT, rs.ENABLE_THINKING = rs.resolve_api_settings(
        args.provider
    )
    get_thread_client()

    combined_path = args.out_dir / "combined_scenarios.jsonl"
    log_path = args.out_dir / "generation_log.jsonl"
    if args.fresh:
        combined_path.write_text("", encoding="utf-8")
        log_path.write_text("", encoding="utf-8")
    else:
        combined_path.touch()
        log_path.touch()

    shared = {
        "dim_static": {dim: rs.build_dim_static(dim) for dim in DIM_ORDER},
        "step1_header": rs.load_prompt("step1_shared_header"),
        "step2_header": rs.load_prompt("step2_shared_header"),
        "step3_header": rs.load_prompt("step3_scenario_summary"),
    }

    combined_done = set() if args.fresh else existing_ids(combined_path)
    tasks = load_tasks(sampled, shared)
    tasks = [t for t in tasks if t["expected_id"] not in combined_done]

    print(
        f"generate tasks={len(tasks)} workers={args.workers} out={args.out_dir}",
        flush=True,
    )
    if not tasks:
        print("Nothing to do.", flush=True)
        return

    completed = 0
    failed = 0
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = {executor.submit(generate_one, t): t for t in tasks}
        for future in as_completed(futures):
            task = futures[future]
            record_id = task["expected_id"]
            try:
                record = future.result()
            except Exception as exc:  # noqa: BLE001
                failed += 1
                append_jsonl(log_path, {"status": "error", "id": record_id, "error": repr(exc)})
                print(f"[error] {record_id}: {exc!r}", flush=True)
                continue

            if record["id"] != record_id:
                failed += 1
                print(f"[error] {record_id}: got {record['id']}", flush=True)
                continue

            append_jsonl(combined_path, record)
            append_jsonl(log_path, {"status": "ok", "id": record_id})
            completed += 1
            if completed % 20 == 0 or completed == len(tasks):
                print(f"progress {completed}/{len(tasks)} failed={failed}", flush=True)

    print(f"done completed={completed} failed={failed}", flush=True)
    print(f"output={combined_path}", flush=True)
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

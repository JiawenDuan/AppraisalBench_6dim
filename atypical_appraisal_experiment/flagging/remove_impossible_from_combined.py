#!/usr/bin/env python3
"""Remove scenarios labeled Impossible from combined_scenarios.jsonl."""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--flagging",
        type=Path,
        default=Path(__file__).resolve().parent / "target_emotion_likelihood_deepseek-chat.jsonl",
    )
    parser.add_argument(
        "--scenarios",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "combined_scenarios.jsonl",
    )
    parser.add_argument(
        "--removed-ids",
        type=Path,
        default=Path(__file__).resolve().parent / "removed_impossible_ids.json",
    )
    args = parser.parse_args()

    impossible_ids: set[str] = set()
    for row in read_jsonl(args.flagging):
        if row.get("label") == "Impossible":
            sid = row.get("id") or row.get("sample_id")
            if sid:
                impossible_ids.add(str(sid))

    kept: list[dict] = []
    removed_rows: list[dict] = []
    for row in read_jsonl(args.scenarios):
        if row["id"] in impossible_ids:
            removed_rows.append(row)
            continue
        kept.append(row)

    with args.scenarios.open("w", encoding="utf-8") as f:
        for row in kept:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    removed_by_emotion = Counter(r.get("emotion") for r in removed_rows)
    args.removed_ids.write_text(
        json.dumps(
            {
                "removed_count": len(removed_rows),
                "remaining_count": len(kept),
                "removed_by_emotion": dict(removed_by_emotion),
                "removed_ids": sorted(r["id"] for r in removed_rows),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"impossible labeled: {len(impossible_ids)}")
    print(f"removed: {len(removed_rows)}")
    print(f"remaining: {len(kept)}")
    print(f"wrote: {args.scenarios}")
    print(f"removed_ids: {args.removed_ids}")


if __name__ == "__main__":
    main()

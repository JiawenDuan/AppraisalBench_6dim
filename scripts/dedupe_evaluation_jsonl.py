#!/usr/bin/env python3
"""
Deduplicate JSONL under output/evaluation: for each file, keep the first line per stable id.

Id resolution (first match wins):
  - sample.scenario_id
  - top-level sample_id
Lines without either key are always kept (order preserved).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def row_dedupe_key(obj: dict) -> str | None:
    sample = obj.get("sample")
    if isinstance(sample, dict):
        sid = sample.get("scenario_id")
        if sid is not None and sid != "":
            return str(sid)
    top = obj.get("sample_id")
    if top is not None and top != "":
        return str(top)
    return None


def dedupe_file(path: Path) -> tuple[int, int, int]:
    """Return (lines_kept, lines_removed_invalid, lines_removed_duplicate)."""
    text = path.read_text(encoding="utf-8")
    out: list[str] = []
    seen: set[str] = set()
    n_invalid = 0
    n_dup = 0

    for line in text.splitlines():
        raw = line.strip()
        if not raw:
            continue
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            n_invalid += 1
            out.append(raw)
            continue
        if not isinstance(obj, dict):
            out.append(raw)
            continue
        key = row_dedupe_key(obj)
        if key is None:
            out.append(raw)
            continue
        if key in seen:
            n_dup += 1
            continue
        seen.add(key)
        out.append(raw)

    new_body = "\n".join(out) + ("\n" if out else "")
    if n_dup > 0:
        path.write_text(new_body, encoding="utf-8")
    return len(out), n_invalid, n_dup


def main() -> None:
    root = Path(__file__).resolve().parent.parent / "output" / "evaluation"
    if not root.is_dir():
        print(f"Missing directory: {root}", file=sys.stderr)
        sys.exit(1)

    paths = sorted(root.rglob("*.jsonl"))
    total_dup = 0
    changed = 0
    for p in paths:
        if p.name.startswith("debug_"):
            continue
        kept, n_inv, n_dup = dedupe_file(p)
        if n_dup:
            changed += 1
            total_dup += n_dup
            rel = p.relative_to(root)
            print(f"{rel}: removed {n_dup} duplicate(s), kept {kept} lines", flush=True)

    print(f"\nDone. Files modified: {changed}, total duplicate lines removed: {total_dup}", flush=True)


if __name__ == "__main__":
    main()

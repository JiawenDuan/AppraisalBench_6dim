#!/usr/bin/env python3
"""Build aligned subset JSONL files keyed by scenario_id (sample id)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

DIMENSIONS = [
    "attention",
    "certainty",
    "effort",
    "pleasantness",
    "responsibility_control",
    "circumstance",
]


def read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    if not path.exists():
        return rows
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--scenarios", type=Path, required=True)
    parser.add_argument("--dialogs", type=Path, required=True)
    parser.add_argument("--questions-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--n", type=int, default=50)
    parser.add_argument(
        "--require-all-dims",
        action="store_true",
        help="Only include ids that have a question row in every dimension file.",
    )
    args = parser.parse_args()

    manifest_ids = [str(r["id"]) for r in read_jsonl(args.manifest) if r.get("id")]

    ids_by_dim: dict[str, set[str]] = {}
    for dim in DIMENSIONS:
        path = args.questions_dir / f"{dim}.jsonl"
        ids_by_dim[dim] = {
            str(r["scenario_id"]) for r in read_jsonl(path) if r.get("scenario_id")
        }

    if args.require_all_dims:
        eligible = set(manifest_ids)
        for dim in DIMENSIONS:
            eligible &= ids_by_dim[dim]
    else:
        eligible = set().union(*ids_by_dim.values())

    selected: list[str] = []
    for sid in manifest_ids:
        if sid not in eligible:
            continue
        selected.append(sid)
        if len(selected) >= args.n:
            break

    if len(selected) < args.n:
        raise SystemExit(
            f"Only found {len(selected)} aligned sample ids (wanted {args.n}). "
            f"Generate more questions or relax --require-all-dims."
        )

    selected_set = set(selected)

    scenarios_by_id = {str(r["id"]): r for r in read_jsonl(args.scenarios) if r.get("id")}
    dialogs_by_id = {
        str(r["scenario_id"]): r for r in read_jsonl(args.dialogs) if r.get("scenario_id")
    }

    missing_s = [s for s in selected if s not in scenarios_by_id]
    missing_d = [s for s in selected if s not in dialogs_by_id]
    if missing_s or missing_d:
        raise SystemExit(f"Missing scenarios={missing_s[:5]} dialogs={missing_d[:5]}")

    out = args.output_dir
    write_jsonl(out / "scenarios.jsonl", [scenarios_by_id[s] for s in selected])
    write_jsonl(out / "dialogs.jsonl", [dialogs_by_id[s] for s in selected])

    q_out = out / "task24_questions"
    for dim in DIMENSIONS:
        rows = [r for r in read_jsonl(args.questions_dir / f"{dim}.jsonl") if r.get("scenario_id") in selected_set]
        order = {s: i for i, s in enumerate(selected)}
        rows.sort(key=lambda r: order[str(r["scenario_id"])])
        if len(rows) != len(selected):
            raise SystemExit(f"{dim}: expected {len(selected)} rows, got {len(rows)}")
        write_jsonl(q_out / f"{dim}.jsonl", rows)

    (out / "sample_ids.json").write_text(
        json.dumps(selected, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote subset n={len(selected)} -> {out}")
    print("sample_ids:", ", ".join(selected[:3]), "...", selected[-1])


if __name__ == "__main__":
    main()

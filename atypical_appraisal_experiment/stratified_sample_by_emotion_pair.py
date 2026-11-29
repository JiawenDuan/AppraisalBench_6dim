#!/usr/bin/env python3
"""Stratified sample: one scenario per emotion-pair layer defined by 1d/seeds and 2d/seed."""

from __future__ import annotations

import argparse
import json
import random
import re
from collections import defaultdict
from pathlib import Path

EMOTIONS = ("anger", "disgust", "fear", "guilt", "joy", "sadness", "shame")
PAIR_RE = re.compile(
    r"^(" + "|".join(EMOTIONS) + r")_to_(" + "|".join(EMOTIONS) + r")(?:_|$)"
)


def parse_pair_from_seed_name(name: str) -> tuple[str, str] | None:
    match = PAIR_RE.match(name.replace(".jsonl", ""))
    if not match:
        return None
    return match.group(1), match.group(2)


def enumerate_strata(repo: Path) -> list[dict]:
    strata: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for dim, seed_dir in (("1d", repo / "1d" / "seeds"), ("2d", repo / "2d" / "seed")):
        for seed_path in sorted(seed_dir.glob("*.jsonl")):
            pair = parse_pair_from_seed_name(seed_path.name)
            if pair is None:
                raise ValueError(f"Cannot parse emotion pair from seed file: {seed_path.name}")
            if pair in seen:
                continue
            seen.add(pair)
            strata.append(
                {
                    "dim": dim,
                    "seed_file": seed_path.name,
                    "source_emotion": pair[0],
                    "target_emotion": pair[1],
                    "pair_key": f"{pair[0]}_to_{pair[1]}",
                }
            )
    return strata


def load_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--input",
        type=Path,
        default=Path(__file__).resolve().parent / "combined_scenarios.jsonl",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path(__file__).resolve().parent / "combined_scenarios_stratified_one_per_pair.jsonl",
    )
    parser.add_argument(
        "--summary",
        type=Path,
        default=Path(__file__).resolve().parent / "combined_scenarios_stratified_one_per_pair_summary.json",
    )
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    repo = Path(__file__).resolve().parent
    strata = enumerate_strata(repo)
    rows = load_jsonl(args.input)

    by_pair: dict[tuple[str, str], list[dict]] = defaultdict(list)
    for row in rows:
        by_pair[(row["source_emotion"], row["emotion"])].append(row)

    rng = random.Random(args.seed)
    sampled: list[dict] = []
    summary_layers: list[dict] = []

    for layer in strata:
        pair = (layer["source_emotion"], layer["target_emotion"])
        candidates = by_pair.get(pair, [])
        entry = {
            **layer,
            "candidate_count": len(candidates),
            "sampled": False,
            "sampled_id": None,
        }
        if candidates:
            pick = rng.choice(candidates)
            sampled.append(pick)
            entry["sampled"] = True
            entry["sampled_id"] = pick["id"]
        summary_layers.append(entry)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        for row in sampled:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    summary = {
        "input": str(args.input),
        "output": str(args.output),
        "random_seed": args.seed,
        "total_layers": len(strata),
        "layers_with_samples": sum(1 for x in summary_layers if x["sampled"]),
        "layers_without_samples": sum(1 for x in summary_layers if not x["sampled"]),
        "sampled_count": len(sampled),
        "layers": summary_layers,
    }
    args.summary.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"Wrote {len(sampled)} samples -> {args.output}")
    print(f"Summary -> {args.summary}")
    print(
        f"Layers: {summary['layers_with_samples']} sampled, "
        f"{summary['layers_without_samples']} empty"
    )


if __name__ == "__main__":
    main()

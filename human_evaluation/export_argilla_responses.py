#!/usr/bin/env python3
"""Export complete Argilla dataset records (including responses) to JSONL.

Environment:
  - ARGILLA_API_KEY (required)
  - ARGILLA_API_URL (optional; default points to the AppraisalBench Space)
"""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Any

import argilla as rg

DEFAULT_API_URL = "https://jiawen9920-appraisalbench-argilla.hf.space"


def jsonable(value: Any) -> Any:
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    if isinstance(value, dict):
        return {str(k): jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [jsonable(v) for v in value]
    if hasattr(value, "to_dict"):
        return jsonable(value.to_dict())
    if hasattr(value, "model_dump"):
        return jsonable(value.model_dump())
    if hasattr(value, "value"):
        return jsonable(value.value)
    return str(value)


def main() -> None:
    p = argparse.ArgumentParser(description="Export complete Argilla dataset records to JSONL.")
    p.add_argument("dataset_name")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--api-url", default=os.environ.get("ARGILLA_API_URL", DEFAULT_API_URL))
    args = p.parse_args()

    api_key = os.environ.get("ARGILLA_API_KEY")
    if not api_key:
        raise SystemExit("ARGILLA_API_KEY is required.")

    client = rg.Argilla(api_url=args.api_url, api_key=api_key)
    dataset = client.datasets(name=args.dataset_name)
    if dataset is None:
        raise SystemExit(f"Dataset not found: {args.dataset_name}")

    records = list(dataset.records)
    annotated = 0
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", encoding="utf-8") as f:
        for idx, record in enumerate(records, 1):
            responses = jsonable(record.responses or {})
            if responses:
                annotated += 1
            item = {
                "dataset_name": args.dataset_name,
                "record_order": idx,
                "id": str(record.id),
                "status": jsonable(record.status),
                "inserted_at": str(record.inserted_at) if record.inserted_at else None,
                "updated_at": str(record.updated_at) if record.updated_at else None,
                "fields": jsonable(record.fields),
                "metadata": jsonable(record.metadata),
                "responses": responses,
                "suggestions": jsonable(record.suggestions or {}),
                "record": jsonable(record.to_dict()),
            }
            f.write(json.dumps(item, ensure_ascii=False) + "\n")

    print(f"saved={args.output}")
    print(f"records={len(records)}")
    print(f"annotated_records={annotated}")


if __name__ == "__main__":
    main()


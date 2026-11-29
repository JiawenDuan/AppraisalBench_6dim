"""Skip scenarios marked flagged=1 in scenarios.jsonl during eval and question building."""
from __future__ import annotations

import json
from pathlib import Path

DEFAULT_SCENARIOS_FILE = (
    Path(__file__).resolve().parent.parent / "output" / "seed2scenario" / "scenarios.jsonl"
)


def load_flagged_scenario_ids(path: str | Path | None) -> frozenset[str]:
    """Return scenario ids with flagged==1. Missing file or field -> empty set."""
    if path is None:
        return frozenset()
    scenario_path = Path(path)
    if not scenario_path.is_file():
        return frozenset()
    flagged: set[str] = set()
    with scenario_path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            if row.get("flagged") != 1:
                continue
            sid = str(row.get("id", "")).strip()
            if sid:
                flagged.add(sid)
    return frozenset(flagged)


def row_scenario_id(row: dict, *, key: str = "scenario_id") -> str:
    return str(row.get(key, row.get("id", ""))).strip()


def should_skip_flagged(
    scenario_id: str,
    flagged_ids: frozenset[str],
    *,
    include_flagged: bool = False,
) -> bool:
    return not include_flagged and bool(flagged_ids) and scenario_id in flagged_ids


def filter_scenario_records(
    records: list[dict],
    flagged_ids: frozenset[str],
    *,
    include_flagged: bool = False,
) -> list[dict]:
    if include_flagged or not flagged_ids:
        return records
    return [r for r in records if str(r.get("id", "")).strip() not in flagged_ids]


def filter_rows_by_scenario_id(
    rows: list[dict],
    flagged_ids: frozenset[str],
    *,
    include_flagged: bool = False,
    id_key: str = "scenario_id",
) -> list[dict]:
    if include_flagged or not flagged_ids:
        return rows
    return [r for r in rows if row_scenario_id(r, key=id_key) not in flagged_ids]


def log_flagged_filter(
    flagged_ids: frozenset[str],
    before: int,
    after: int,
    *,
    label: str = "rows",
) -> None:
    if not flagged_ids or before == after:
        return
    removed = before - after
    print(
        f"Skipping flagged=1 scenarios: removed {removed} {label} "
        f"({len(flagged_ids)} flagged ids in scenarios file)",
        flush=True,
    )


def filter_rows_with_dialog(
    rows: list[dict],
    dialog_by_id: dict[str, str] | None,
    *,
    id_key: str = "scenario_id",
) -> list[dict]:
    """Keep only rows whose scenario_id exists in dialog_by_id (no-op if dialog map unset)."""
    if not dialog_by_id:
        return rows
    return [r for r in rows if row_scenario_id(r, key=id_key) in dialog_by_id]


def log_missing_dialog_filter(before: int, after: int, *, label: str = "questions") -> None:
    if before == after:
        return
    removed = before - after
    print(
        f"Skipping scenarios without dialog in --dialog_file: removed {removed} {label}",
        flush=True,
    )


def scenario_id_from_eval_record(row: dict) -> str:
    """Extract scenario_id from task1/3 jsonl or task2/4 nested sample block."""
    sid = row.get("sample_id")
    if sid is not None:
        return str(sid).strip()
    sample = row.get("sample")
    if isinstance(sample, dict):
        sid = sample.get("scenario_id")
        if sid is not None:
            return str(sid).strip()
    return row_scenario_id(row)


def load_existing_eval_scenario_ids(path: str | Path) -> set[str]:
    """Collect scenario_ids already present in an eval output jsonl (for append resume)."""
    path = Path(path)
    done: set[str] = set()
    if not path.is_file():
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
            sid = scenario_id_from_eval_record(row)
            if sid:
                done.add(sid)
    return done

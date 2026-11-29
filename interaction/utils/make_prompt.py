"""
Build role_desc for Experiencer and Responder from one profile row + one corpus row.
Used by run_dialog.py to fill Experiencer/Responder templates (e.g. experiencer.txt, responder.txt).
"""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from seed2scenario.appraisal_dimensions_static import DIM_META, DIM_ORDER  # noqa: E402

# Corpus TSV columns for appraisal (six dimensions; matches DIM_ORDER / corpus schema)
APPRAISAL_KEYS = [
    "Attention", "Certainty", "Effort", "Pleasant",
    "Responsibility_Control", "Circumstance",
]

ADV_APPRAISAL_DIM_ORDER = [(k, DIM_META[k].output_name) for k in DIM_ORDER]


def _prompt_dir():
    """Interaction prompt folder: interaction/prompt/"""
    return Path(__file__).resolve().parent.parent / "prompt"


def _format_appraisal_values(corpus_row: dict) -> str:
    """Turn one corpus row into a single line: Attention: 3, Certainty: 1, ..."""
    parts = []
    for k in APPRAISAL_KEYS:
        v = corpus_row.get(k, "")
        parts.append(f"{k}: {v}")
    return ", ".join(parts)


def _format_appraisal_expansions(
    scenario_row: dict,
    *,
    anchor_values: frozenset[int] | None = None,
) -> str:
    """
    Format appraisal_expansion fields from a scenarios.jsonl row.

    When anchor_values is set (e.g. {0, 3}), only include matching dimensions.
    """
    appraisals = scenario_row.get("appraisals", {})
    if not isinstance(appraisals, dict):
        return ""

    lines = []
    for dim_key, dim_name in ADV_APPRAISAL_DIM_ORDER:
        dim_block = appraisals.get(dim_key, {})
        if not isinstance(dim_block, dict):
            continue
        expansion = str(dim_block.get("appraisal_expansion", "")).strip()
        if not expansion:
            continue
        if anchor_values is not None:
            raw_value = dim_block.get("value")
            try:
                value = int(raw_value)
            except (TypeError, ValueError):
                continue
            if value not in anchor_values:
                continue
            lines.append(f"{dim_name} (value {value}): {expansion}")
        else:
            lines.append(f"{dim_name}: {expansion}")
    return "\n".join(lines)


def _format_anchor_appraisal_expansions(scenario_row: dict) -> str:
    """Appraisal expansions for polar dimensions only (value 0 or 3)."""
    return _format_appraisal_expansions(scenario_row, anchor_values=frozenset({0, 3}))


def _reversed_appraisal_dim_keys(scenario_row: dict) -> list[str]:
    """Dimensions deliberately changed for atypical emotion reframing."""
    converted = scenario_row.get("converted_appraisal_values") or {}
    if not isinstance(converted, dict):
        return []
    return [dim_key for dim_key, _ in ADV_APPRAISAL_DIM_ORDER if dim_key in converted]


def _format_reversed_appraisal_expansions(scenario_row: dict, *, compact: bool = False) -> str:
    """
    Cues for reversed (converted) dimensions only.

    compact=True (dialog): value + one short scenario cue—no full appraisal_expansion.
    compact=False: full scenario and appraisal expansions (debug / legacy).
    """
    converted = scenario_row.get("converted_appraisal_values") or {}
    if not isinstance(converted, dict) or not converted:
        return ""

    appraisals = scenario_row.get("appraisals", {})
    if not isinstance(appraisals, dict):
        return ""

    blocks: list[str] = []
    for dim_key, dim_name in ADV_APPRAISAL_DIM_ORDER:
        if dim_key not in converted:
            continue
        dim_block = appraisals.get(dim_key, {})
        if not isinstance(dim_block, dict):
            continue
        try:
            value = int(converted[dim_key])
        except (TypeError, ValueError):
            value = dim_block.get("value")
        scenario_expansion = str(dim_block.get("scenario_expansion", "")).strip()
        appraisal_expansion = str(dim_block.get("appraisal_expansion", "")).strip()
        if not scenario_expansion and not appraisal_expansion:
            continue

        if compact:
            cue = scenario_expansion or appraisal_expansion
            if len(cue) > 140:
                cue = cue[:137].rstrip() + "..."
            blocks.append(f"- {dim_name} (value {value}): {cue}")
            continue

        parts = [f"{dim_name} (value {value}):"]
        if scenario_expansion:
            parts.append(f"  Scenario detail: {scenario_expansion}")
        if appraisal_expansion:
            parts.append(f"  Appraisal perspective: {appraisal_expansion}")
        blocks.append("\n".join(parts))
    return "\n\n".join(blocks)


def prompt_user(profile_row: dict, corpus_row: dict, template_path: str | Path | None = None) -> str:
    """
    Build Experiencer role_desc from one profile row and one corpus row.

    - profile_row: from translated_user_profile.jsonl, must have "player" (persona).
    - corpus_row: from emotion_appraisal_corpus.tsv, must have "Sentence" and the six appraisal columns.
    """
    if template_path is None:
        template_path = _prompt_dir() / "user_base.txt"
    template_path = Path(template_path)
    template = template_path.read_text(encoding="utf-8")

    persona = profile_row.get("player", "")
    situation = corpus_row.get("Sentence", "")
    appraisal_values = _format_appraisal_values(corpus_row)

    return template.replace("{persona}", persona).replace(
        "{situation}", situation
    ).replace("{appraisal_values}", appraisal_values)


def prompt_advanced_user(scenario_row: dict, template_path: str | Path | None = None) -> str:
    """
    Build advanced Experiencer role_desc from one scenarios.jsonl row.

    Expected keys in scenario_row:
    - "scenario": current event text
    - "emotion": target emotion label
    - "appraisals": dict with per-dimension "appraisal_expansion"
    """
    if template_path is None:
        template_path = _prompt_dir() / "experiencer.txt"
    template = Path(template_path).read_text(encoding="utf-8")

    scenario = str(scenario_row.get("scenario", "")).strip()
    emotion = str(scenario_row.get("emotion", "")).strip()
    seed_event = str(scenario_row.get("seed_event", "")).strip()
    appraisal = _format_appraisal_expansions(scenario_row)
    anchor_appraisal = _format_anchor_appraisal_expansions(scenario_row) or appraisal

    return (
        template
        .replace("{scenario}", scenario)
        .replace("{appraisal}", appraisal)
        .replace("{anchor_appraisal}", anchor_appraisal)
        .replace("{emotion}", emotion)
        .replace("{seed_event}", seed_event)
    )


def prompt_assistant(template_path: str | Path | None = None) -> str:
    """
    Read Responder role_desc from a fixed prompt file (e.g. responder.txt).
    Path is normally set from shell via run_dialog.py (--assistant_prompt).
    """
    if template_path is None:
        template_path = _prompt_dir() / "responder.txt"
    return Path(template_path).read_text(encoding="utf-8").strip()


def prompt_atypical_user(scenario_row: dict, template_path: str | Path | None = None) -> str:
    """
    Build atypical Experiencer role_desc from one combined_scenarios.jsonl row.

    Emphasizes reversed (converted) appraisal dimensions only—not all value-0/3 anchors.
    """
    if template_path is None:
        template_path = _prompt_dir() / "atypical_experiencer.txt"
    template = Path(template_path).read_text(encoding="utf-8")

    scenario = str(scenario_row.get("scenario", "")).strip()
    emotion = str(scenario_row.get("emotion", "")).strip()
    seed_event = str(scenario_row.get("seed_event", "")).strip()
    source_emotion = str(scenario_row.get("source_emotion", "")).strip()
    reversed_appraisal = _format_reversed_appraisal_expansions(scenario_row, compact=False)
    if not reversed_appraisal:
        reversed_appraisal = "(No reversed appraisal dimensions recorded for this scenario.)"

    return (
        template
        .replace("{scenario}", scenario)
        .replace("{reversed_appraisal}", reversed_appraisal)
        .replace("{anchor_appraisal}", reversed_appraisal)  # backward compat for old templates
        .replace("{emotion}", emotion)
        .replace("{source_emotion}", source_emotion)
        .replace("{seed_event}", seed_event)
    )


def prompt_advanced_assistant(scenario_row: dict, template_path: str | Path | None = None) -> str:
    """
    Build advanced Responder role_desc from one scenarios.jsonl row.

    Expected keys in scenario_row:
    - "seed_event": brief event summary for the Responder to bring up
    """
    if template_path is None:
        template_path = _prompt_dir() / "responder.txt"
    template = Path(template_path).read_text(encoding="utf-8").strip()

    seed_event = str(scenario_row.get("seed_event", "")).strip()
    return template.replace("{seed_event}", seed_event)


def build_user_and_assistant_descs(
    profile_row: dict,
    corpus_row: dict,
    user_prompt_path: str | Path | None = None,
    assistant_prompt_path: str | Path | None = None,
):
    """
    Return (experiencer_desc, responder_desc) for one (profile, corpus) pair.
    Parameter names user_prompt_path / assistant_prompt_path match CLI flags for compatibility.
    """
    user_desc = prompt_user(profile_row, corpus_row, template_path=user_prompt_path)
    assistant_desc = prompt_assistant(template_path=assistant_prompt_path)
    return user_desc, assistant_desc

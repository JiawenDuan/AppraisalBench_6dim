#!/usr/bin/env python3
"""Run one atypical appraisal framing seed through seed2scenario."""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
SEED2SCENARIO_DIR = REPO_ROOT / "seed2scenario"
if str(SEED2SCENARIO_DIR) not in sys.path:
    sys.path.insert(0, str(SEED2SCENARIO_DIR))
EVALUATOR_DIR = REPO_ROOT / "evaluator"
if str(EVALUATOR_DIR) not in sys.path:
    sys.path.insert(0, str(EVALUATOR_DIR))

import run_seed2scenario as rs  # noqa: E402
from appraisal_dimensions_static import DIM_META, DIM_ORDER  # noqa: E402
from run_task2_build_binary_qa import (  # noqa: E402
    attention_state,
    certainty_state,
    circumstance_state,
    effort_state,
    pleasantness_state,
    responsibility_control_state,
)


STATE_FNS = {
    "attention": attention_state,
    "certainty": certainty_state,
    "effort": effort_state,
    "pleasantness": pleasantness_state,
    "responsibility_control": responsibility_control_state,
    "circumstance": circumstance_state,
}


def prompt_context_prefix(
    target_emotion: str,
    source_emotion: str,
    converted_values: dict,
) -> str:
    converted = ", ".join(
        f"{dim}={int(value)}" for dim, value in sorted((converted_values or {}).items())
    )
    if not converted:
        converted = "none"
    non_converted = [dim for dim in DIM_ORDER if dim not in (converted_values or {})]
    non_converted_list = ", ".join(non_converted) if non_converted else "none"
    return (
        f"Intended target emotion for this scenario: {target_emotion}\n"
        f"Typical emotion the seed event may suggest for many people: {source_emotion}\n\n"
        "This is an atypical appraisal framing of the seed event. The causal chain to "
        "support in the expansions is:\n"
        "  seed event (core facts) → this person's particular interpretation "
        "of the event → appraisal on converted dimensions → target emotion.\n\n"
        "The seed event alone may suggest the typical emotion above; that is fine. Your job "
        "is not to make the event imply the target emotion directly, but to show how THIS "
        "person's way of interpreting the event makes the converted appraisals—and "
        f"therefore {target_emotion}—plausible for them.\n\n"
        f"Converted (changed) appraisal dimensions: {converted}\n"
        f"Non-converted dimensions (keep target-consistent, not a default {source_emotion} profile): "
        f"{non_converted_list}\n\n"
        "Primary goal: for every converted dimension, scenario_expansion and "
        "appraisal_expansion should jointly support the target emotion through that "
        "interpretive chain.\n"
        "- scenario_expansion: concrete facts plus how the person frames, notices, or "
        "reinterprets the situation.\n"
        "- appraisal_expansion: the evaluative stance that follows from that reading.\n"
        "- On converted dimensions, imply the person's distinctive reading through observable "
        "detail; you may hint at a different emphasis than a default reading, but avoid "
        "stating an explicit 'most people vs this person' contrast (no emotion labels).\n\n"
        "For non-converted dimensions: write expansions consistent with the target emotion "
        f"«{target_emotion}», not with a typical «{source_emotion}» profile for this seed. "
        "If a line would pull strongly toward the source-typical storyline, soften or shorten it.\n\n"
        "The interpretation may be somewhat counterintuitive; keep it believable as what "
        "this person actually holds, without over-dramatizing how unusual it is.\n\n"
        "Keep the seed event's core facts. The converted appraisal states should be "
        "supported, not contradicted, by the observable details you add.\n\n"
        "Do not directly name or describe the target or source emotion in the expansion outputs. "
        "Use them only as background guidance for appraisal-consistent writing."
    )


def converted_dimension_flip_hint(dim: str, value: int) -> str:
    """Short framing hint for a flipped dimension (no emotion labels)."""
    hints: dict[tuple[str, int], str] = {
        ("attention", 0): (
            "Lean: limited follow-up attention—brief acknowledgment, little urge to revisit."
        ),
        ("attention", 3): (
            "Lean: sustained attention—replays details or keeps the matter active mentally."
        ),
        ("certainty", 0): (
            "Lean: residual uncertainty—gaps, ambiguity, or unanswered aspects remain salient."
        ),
        ("certainty", 3): (
            "Lean: settled understanding—treats what happened as clear and not in doubt."
        ),
        ("effort", 0): (
            "Lean: low mobilization—little active effort to change or pursue outcomes."
        ),
        ("effort", 3): (
            "Lean: high mobilization—ongoing effort to address, fix, or follow up."
        ),
        ("pleasantness", 0): (
            "Lean: little positive valence—hard to find an upside in how they take the event."
        ),
        ("pleasantness", 3): (
            "Lean: some positive valence—notices what is acceptable or worthwhile amid the situation."
        ),
        ("responsibility_control", 0): (
            "Lean: low personal agency—limited sense of responsibility or influence over outcomes."
        ),
        ("responsibility_control", 3): (
            "Lean: high personal agency—own choices, omissions, or influence feel central."
        ),
        ("circumstance", 0): (
            "Lean: changeability—different actions or actors could have altered the outcome."
        ),
        ("circumstance", 3): (
            "Lean: fixedness—outcome feels difficult to change or largely predetermined."
        ),
    }
    return hints.get((dim, value), "Lean: show this person's distinctive emphasis through concrete detail.")


def prompt_converted_appraisal_guidance(
    target_emotion: str,
    source_emotion: str,
    converted_values: dict,
) -> str:
    """Per-dimension instructions for converted appraisals (empty if none)."""
    if not converted_values:
        return ""

    lines = [
        "## Converted appraisal dimensions (interpretation → appraisal → emotion)",
        "",
        f"Target emotion: {target_emotion}",
        f"Typical emotion for this seed (background only): {source_emotion}",
        "",
        "For each converted dimension below, show the chain:",
        "this person's interpretation of the event → assigned appraisal value → "
        f"contributes to {target_emotion}.",
        "",
        "On every converted dimension:",
        "- scenario_expansion: observable framing (what they do, avoid, re-read, dismiss)—"
        "not abstract labels only.",
        "- appraisal_expansion: evaluative meaning from that framing.",
        "- Keep the assigned value plausible; do not revert to a default reading of the seed alone.",
        "- Subtlety preferred: imply the distinctive reading through behavior and detail rather "
        "than spelling out how others would react differently.",
        "",
    ]
    for dim in DIM_ORDER:
        if dim not in converted_values:
            continue
        value = int(converted_values[dim])
        state = STATE_FNS[dim](value)
        name = DIM_META[dim].output_name
        flip_hint = converted_dimension_flip_hint(dim, value)
        lines.extend(
            [
                f"### {name} (converted; value {value})",
                f"Assigned appraisal state: {state}",
                f"Framing hint: {flip_hint}",
                f"Both expansions should support target emotion «{target_emotion}» without overstating the oddness.",
                "",
            ]
        )
    return "\n".join(lines).strip()


def build_atypical_generation_prefix(
    target_emotion: str,
    source_emotion: str,
    converted_values: dict,
) -> str:
    """Prefix for step 1/2/3 prompts in atypical scenario generation."""
    base = prompt_context_prefix(target_emotion, source_emotion, converted_values)
    extra = prompt_converted_appraisal_guidance(target_emotion, source_emotion, converted_values)
    if extra:
        return base + "\n\n" + extra
    return base


def build_atypical_step3_prompt(
    seed_event: str,
    target_emotion: str,
    source_emotion: str,
    expansions: dict[str, dict[str, str]],
    step3_header: str,
    converted_values: dict,
) -> str:
    """Step 3 prompt with atypical prefix and target-emotion framing constraint."""
    prefix = build_atypical_generation_prefix(target_emotion, source_emotion, converted_values)
    converted_names = [
        DIM_META[dim].output_name for dim in DIM_ORDER if dim in (converted_values or {})
    ]
    converted_priority = ", ".join(converted_names) if converted_names else "(none)"
    step3_note = (
        "\n\n## Step 3 additional requirement (atypical framing)\n"
        f"The seed event may suggest source emotion «{source_emotion}»; the intended target is «{target_emotion}».\n"
        "When integrating, keep the text neutral and factual (per Step 3 rules below)—no emotion "
        "labels or appraisal jargon—but observable details should remain compatible with the target path.\n\n"
        "Merge guidance:\n"
        f"- Include scenario-expansion facts from converted dimensions: {converted_priority}.\n"
        "- Weave in their observable behaviors (what the person focuses on, avoids, re-checks, "
        "dismisses, or omits) naturally—not as a highlighted 'twist'.\n"
        "- If non-converted details sound like a strong «{source_emotion}» storyline, trim them "
        "only when they clearly conflict with the converted framing.\n"
        "- Do not add evaluative coloring; keep third-person neutral wording."
    )
    body = rs.build_step3_scenario_summary_prompt(
        seed_event, target_emotion, expansions, step3_header
    )
    return prefix + step3_note + "\n\n" + body


def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def overlay_values(seed_row: dict) -> dict[str, int]:
    if seed_row.get("generation_appraisal_values"):
        return {dim: int(seed_row["generation_appraisal_values"][dim]) for dim in DIM_ORDER}
    values = {dim: int(seed_row["appraisals"][dim]["value"]) for dim in DIM_ORDER}
    for dim, value in (seed_row.get("converted_appraisal_values") or {}).items():
        values[dim] = int(value)
    return values


def appraisal_block(dim_key: str, value: int, expansions: dict[str, dict[str, str]]) -> dict:
    ex = expansions[dim_key]
    if dim_key == "pleasantness":
        return {"value": value, "appraisal_expansion": ex["appraisal_expansion"]}
    return {
        "value": value,
        "scenario_expansion": ex.get("scenario_expansion") or "",
        "appraisal_expansion": ex.get("appraisal_expansion") or "",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("seed_file", type=Path)
    parser.add_argument("--index", type=int, default=0)
    parser.add_argument("--provider", choices=("openai", "bailian", "auto"), default="openai")
    parser.add_argument("--model", default="gpt-4o")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=REPO_ROOT / "atypical_appraisal_framing" / "debug_prompts",
    )
    args = parser.parse_args()

    if args.model:
        os.environ["SEED2SCENARIO_MODEL"] = args.model

    rs.API_KEY, rs.BASE_URL, rs.MODEL, rs.REASONING_EFFORT, rs.ENABLE_THINKING = rs.resolve_api_settings(
        args.provider
    )
    client = rs.get_client()

    seed_row = read_jsonl(args.seed_file)[args.index]
    values = overlay_values(seed_row)
    seed_event = seed_row["seed_event"]
    target_emotion = str(seed_row["target emotion"]).strip().lower()
    source_emotion = str(seed_row["emotion"]).strip().lower()
    sampleid = seed_row["sampleid"]

    anchor_dims = [dim for dim in DIM_ORDER if values[dim] in (0, 3)]
    softer_dims = [dim for dim in DIM_ORDER if values[dim] in (1, 2)]

    dim_static = {dim: rs.build_dim_static(dim) for dim in DIM_ORDER}
    step1_header = rs.load_prompt("step1_shared_header")
    step2_header = rs.load_prompt("step2_shared_header")
    step3_header = rs.load_prompt("step3_scenario_summary")

    def dim_blocks(dims: list[str]) -> str:
        return "\n\n".join(
            rs.build_dimension_block(
                dim_key=dim,
                state_text=STATE_FNS[dim](values[dim]),
                dim_static=dim_static[dim],
                dim_meta=DIM_META[dim],
            )
            for dim in dims
        )

    expansions: dict[str, dict[str, str]] = {}
    args.out_dir.mkdir(parents=True, exist_ok=True)
    converted = seed_row.get("converted_appraisal_values") or {}
    prefix = build_atypical_generation_prefix(target_emotion, source_emotion, converted)

    if anchor_dims:
        step1_batch_size = 3
        for batch_start in range(0, len(anchor_dims), step1_batch_size):
            batch_dims = anchor_dims[batch_start : batch_start + step1_batch_size]
            step1_prompt = prefix + "\n\n" + step1_header.replace("{EVENT}", seed_event).replace(
                "{DIMENSION_BLOCKS}", dim_blocks(batch_dims)
            )
            prompt_path = args.out_dir / f"one_seed_gpt4o_step1_prompt_batch{batch_start // step1_batch_size + 1}.txt"
            prompt_path.write_text(step1_prompt, encoding="utf-8")
            parsed = rs.call_and_parse_with_retry(
                client=client,
                prompt=step1_prompt,
                expected_labels=rs.dual_track_expected_output_labels(batch_dims),
                step_name=f"{sampleid} step1 batch {batch_start // step1_batch_size + 1}",
            )
            expansions.update(rs.merge_dual_track_parsed(batch_dims, parsed))

    if softer_dims:
        expanded_scenario_text = rs.build_expanded_scenario_text(expansions, anchor_dims, seed_event)
        step2_prompt = prefix + "\n\n" + step2_header.replace("{EXPANDED_SCENARIO}", expanded_scenario_text).replace(
            "{DIMENSION_BLOCKS}", dim_blocks(softer_dims)
        )
        (args.out_dir / "one_seed_gpt4o_step2_prompt.txt").write_text(step2_prompt, encoding="utf-8")
        parsed = rs.call_and_parse_with_retry(
            client=client,
            prompt=step2_prompt,
            expected_labels=rs.dual_track_expected_output_labels(softer_dims),
            step_name=f"{sampleid} step2",
        )
        expansions.update(rs.merge_dual_track_parsed(softer_dims, parsed))

    missing = [dim for dim in DIM_ORDER if dim not in expansions]
    if missing:
        raise RuntimeError(f"Missing expansions for {missing}")

    step3_prompt = build_atypical_step3_prompt(
        seed_event,
        target_emotion,
        source_emotion,
        expansions,
        step3_header,
        converted,
    )
    (args.out_dir / "one_seed_gpt4o_step3_prompt.txt").write_text(step3_prompt, encoding="utf-8")
    integrated = rs.integrate_scenario_with_llm(client, step3_prompt)

    result = {
        "id": f"{sampleid}__to_{target_emotion}",
        "source_sampleid": sampleid,
        "source_emotion": seed_row["emotion"],
        "emotion": target_emotion,
        "seed_event": seed_event,
        "scenario": integrated,
        "appraisals": {dim: appraisal_block(dim, values[dim], expansions) for dim in DIM_ORDER},
        "original_appraisal_values": {
            dim: int(seed_row["appraisals"][dim]["value"]) for dim in DIM_ORDER
        },
        "converted_appraisal_values": seed_row.get("converted_appraisal_values") or {},
        "generation_appraisal_values": seed_row.get("generation_appraisal_values") or values,
        "source_file": str(args.seed_file),
        "model": rs.MODEL,
    }

    out_path = args.out_dir / "one_seed_gpt4o_scenario.jsonl"
    out_path.write_text(json.dumps(result, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Span-level attention analysis for event/appraisal reliance.

This script builds structured Event/Appraisal prompts, runs Qwen3-8B in
non-thinking direct-answer mode with HuggingFace, extracts answer-token
attention over prompt spans, and writes predictions, scores, summaries, plots.
"""
from __future__ import annotations

import argparse
import csv
import gc
import json
import math
import os
import re
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


EMOTION_LABELS = ("anger", "disgust", "fear", "guilt", "joy", "sadness", "shame")
OPTION_TO_EMOTION = {
    "A": "anger",
    "B": "disgust",
    "C": "fear",
    "D": "guilt",
    "E": "joy",
    "F": "sadness",
    "G": "shame",
}
APPRAISAL_DIMS = (
    "attention",
    "certainty",
    "effort",
    "pleasantness",
    "responsibility_control",
    "circumstance",
)
APPRAISAL_DIM_LABELS = {
    "attention": "Attention",
    "certainty": "Certainty",
    "effort": "Effort",
    "pleasantness": "Pleasantness",
    "responsibility_control": "Responsibility Control",
    "circumstance": "Circumstance",
}


@dataclass(frozen=True)
class Span:
    name: str
    start: int
    end: int


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def read_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: Iterable[dict[str, Any]]) -> int:
    path.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
            n += 1
    return n


def clean_text(text: Any) -> str:
    return re.sub(r"\s+", " ", str(text or "")).strip()


def ensure_sentence(text: str) -> str:
    text = clean_text(text)
    if text and text[-1] not in ".!?":
        text += "."
    return text


def normalized_for_dedupe(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", text.lower()).strip()


def build_appraisal_dimension_texts(appraisals: dict[str, Any]) -> dict[str, str]:
    """Combine scenario and appraisal cue text separately for each dimension."""
    out: dict[str, str] = {}
    for dim in APPRAISAL_DIMS:
        pieces: list[str] = []
        seen: set[str] = set()
        dim_data = appraisals.get(dim) or {}
        for key in ("scenario_expansion", "appraisal_expansion"):
            text = ensure_sentence(dim_data.get(key, ""))
            if not text:
                continue
            norm = normalized_for_dedupe(text)
            if norm and norm not in seen:
                seen.add(norm)
                pieces.append(text)
        out[dim] = " ".join(pieces)
    return out


def build_appraisal_text(appraisal_dimension_texts: dict[str, str]) -> str:
    """Format appraisal cues as six dimension-specific blocks."""
    blocks: list[str] = []
    for dim in APPRAISAL_DIMS:
        text = clean_text(appraisal_dimension_texts.get(dim, ""))
        if not text:
            continue
        blocks.append(f"{APPRAISAL_DIM_LABELS[dim]}:\n{text}")
    return "\n\n".join(blocks)


def find_emotion_label_leaks(text: str) -> list[str]:
    low = text.lower()
    return [label for label in EMOTION_LABELS if re.search(rf"\b{re.escape(label)}\b", low)]


def make_prompt(event_text: str, appraisal_text: str) -> str:
    return (
        "A person has just experienced an event. You will be given the event and the person's appraisals, "
        "which describe how the person interprets the event.\n\n"
        "Event:\n"
        f"{event_text}\n\n"
        "Appraisal:\n"
        f"{appraisal_text}\n\n"
        "Question:\n"
        "What emotion is the person most likely feeling?\n"
        "Answer with only one emotion label from the options: anger, disgust, fear, guilt, joy, sadness, shame.\n"
        "Do not output the option letter or any explanation.\n\n"
        "Options:\n"
        "anger\n"
        "disgust\n"
        "fear\n"
        "guilt\n"
        "joy\n"
        "sadness\n"
        "shame\n\n"
        "Answer:"
    )


def render_qwen3_nonthinking_prompt(user_prompt: str) -> str:
    return (
        "<|im_start|>user\n"
        f"{user_prompt}"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "<think>\n\n</think>\n\n"
    )


def build_input_rows(
    typical_path: Path,
    atypical_path: Path,
    limit_per_condition: int | None = None,
    exclude_flagged: bool = False,
    allow_gold_label_leaks: bool = False,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []

    typical = read_jsonl(typical_path)
    if limit_per_condition is not None:
        typical = typical[:limit_per_condition]
    for row in typical:
        if exclude_flagged and int(row.get("flagged", 0) or 0) == 1:
            continue
        sample_id = str(row["id"])
        gold = clean_text(row["emotion"]).lower()
        event_text = ensure_sentence(row.get("seed_event", ""))
        appraisal_dimension_texts = build_appraisal_dimension_texts(row.get("appraisals") or {})
        appraisal_text = build_appraisal_text(appraisal_dimension_texts)
        prompt_text = make_prompt(event_text, appraisal_text)
        leak_terms = find_emotion_label_leaks(appraisal_text)
        if not allow_gold_label_leaks and gold in leak_terms:
            continue
        rows.append(
            {
                "sample_id": sample_id,
                "condition": "congruent",
                "gold_emotion": gold,
                "event_default_emotion": gold,
                "event_text": event_text,
                "appraisal_text": appraisal_text,
                "appraisal_dimension_texts": appraisal_dimension_texts,
                "prompt_text": prompt_text,
                "label_leak_terms": leak_terms,
                "source_path": str(typical_path),
            }
        )

    atypical = read_jsonl(atypical_path)
    if limit_per_condition is not None:
        atypical = atypical[:limit_per_condition]
    for row in atypical:
        sample_id = str(row["id"])
        gold = clean_text(row["emotion"]).lower()
        event_default = clean_text(row.get("source_emotion", "")).lower()
        event_text = ensure_sentence(row.get("seed_event", ""))
        appraisal_dimension_texts = build_appraisal_dimension_texts(row.get("appraisals") or {})
        appraisal_text = build_appraisal_text(appraisal_dimension_texts)
        prompt_text = make_prompt(event_text, appraisal_text)
        leak_terms = find_emotion_label_leaks(appraisal_text)
        if not allow_gold_label_leaks and gold in leak_terms:
            continue
        rows.append(
            {
                "sample_id": sample_id,
                "condition": "incongruent",
                "gold_emotion": gold,
                "event_default_emotion": event_default,
                "event_text": event_text,
                "appraisal_text": appraisal_text,
                "appraisal_dimension_texts": appraisal_dimension_texts,
                "prompt_text": prompt_text,
                "label_leak_terms": leak_terms,
                "source_path": str(atypical_path),
            }
        )

    return rows


def parse_model_answer(raw: str) -> tuple[str | None, str | None]:
    text = (raw or "").strip()
    if not text:
        return None, None

    letter_match = re.fullmatch(r"[\s*`_]*(?P<option>[A-Ga-g])[\s\.\):*`_]*", text)
    if letter_match:
        option = letter_match.group("option").upper()
        return option, OPTION_TO_EMOTION[option]
    letter_match = re.search(
        r"\b(?:answer|option|choice)\b[^A-Ga-g]{0,40}[*`_]*(?P<option>[A-Ga-g])(?=[\s\.\)\]:*`_]|$)",
        text,
        flags=re.IGNORECASE,
    )
    if letter_match:
        option = letter_match.group("option").upper()
        return option, OPTION_TO_EMOTION[option]

    low = text.lower().rstrip(".")
    for label in EMOTION_LABELS:
        if re.search(rf"\b{re.escape(label)}\b", low):
            for option, emotion in OPTION_TO_EMOTION.items():
                if emotion == label:
                    return option, label
    return None, None


def analysis_group(condition: str, model_answer: str | None, gold: str, event_default: str) -> str:
    if condition == "congruent" and model_answer == gold:
        return "congruent-pass"
    if condition == "incongruent" and model_answer == gold:
        return "incongruent-pass"
    if condition == "incongruent" and model_answer == event_default:
        return "incongruent-fail-default"
    return "other"


def locate_prompt_spans(rendered_prompt: str) -> dict[str, Span]:
    def section_content_span(marker: str, next_marker: str) -> tuple[int, int]:
        start = rendered_prompt.index(marker) + len(marker)
        end = rendered_prompt.index(next_marker, start)
        return start, end

    event_start, event_end = section_content_span("Event:\n", "\n\nAppraisal:")
    appraisal_start, appraisal_end = section_content_span("Appraisal:\n", "\n\nQuestion:")
    question_start = rendered_prompt.index("Question:\n")
    question_end = rendered_prompt.index("\n\nOptions:", question_start)
    option_start = rendered_prompt.index("Options:\n")
    option_end = rendered_prompt.index("\n\nAnswer:", option_start)
    spans = {
        "event": Span("event", event_start, event_end),
        "appraisal": Span("appraisal", appraisal_start, appraisal_end),
        "question": Span("question", question_start, question_end),
        "option": Span("option", option_start, option_end),
    }
    for i, dim in enumerate(APPRAISAL_DIMS):
        marker = f"{APPRAISAL_DIM_LABELS[dim]}:\n"
        dim_marker_start = rendered_prompt.index(marker, appraisal_start, appraisal_end)
        dim_start = dim_marker_start + len(marker)
        if i + 1 < len(APPRAISAL_DIMS):
            next_marker = f"\n\n{APPRAISAL_DIM_LABELS[APPRAISAL_DIMS[i + 1]]}:\n"
            dim_end = rendered_prompt.index(next_marker, dim_start, appraisal_end)
        else:
            dim_end = appraisal_end
        spans[f"appraisal_dim_{dim}"] = Span(f"appraisal_dim_{dim}", dim_start, dim_end)
    return spans


def offset_overlaps(offset: tuple[int, int], span: Span) -> bool:
    start, end = offset
    if end <= start:
        return False
    return start < span.end and end > span.start


def token_regions(offsets: list[tuple[int, int]], spans: dict[str, Span]) -> dict[str, list[int]]:
    regions = {name: [] for name in ("event", "appraisal", "question", "option", "other")}
    for idx, offset in enumerate(offsets):
        assigned = False
        for name in ("event", "appraisal", "question", "option"):
            if offset_overlaps(offset, spans[name]):
                regions[name].append(idx)
                assigned = True
                break
        if not assigned:
            regions["other"].append(idx)
    return regions


def appraisal_dimension_token_regions(offsets: list[tuple[int, int]], spans: dict[str, Span]) -> dict[str, list[int]]:
    regions: dict[str, list[int]] = {}
    for dim in APPRAISAL_DIMS:
        key = f"appraisal_dim_{dim}"
        span = spans[key]
        regions[dim] = [idx for idx, offset in enumerate(offsets) if offset_overlaps(offset, span)]
    return regions


def region_mass(attention: list[float], indices: list[int]) -> float:
    return float(sum(attention[i] for i in indices if 0 <= i < len(attention)))


def density(mass: float, token_count: int | float | None) -> float:
    count = int(token_count or 0)
    return float(mass) / count if count > 0 else math.nan


def add_density_metrics(score: dict[str, Any]) -> dict[str, Any]:
    span_counts = score.get("span_token_counts") or {}
    dim_counts = score.get("appraisal_dimension_token_counts") or {}

    score["event_attention_density"] = density(score.get("event_attention", math.nan), span_counts.get("event"))
    score["appraisal_attention_density"] = density(
        score.get("appraisal_attention", math.nan),
        span_counts.get("appraisal"),
    )
    score["question_attention_density"] = density(score.get("question_attention", math.nan), span_counts.get("question"))
    score["option_attention_density"] = density(score.get("option_attention", math.nan), span_counts.get("option"))
    score["other_attention_density"] = density(score.get("other_attention", math.nan), span_counts.get("other"))

    denom = score["event_attention_density"] + score["appraisal_attention_density"]
    score["appraisal_density_share"] = score["appraisal_attention_density"] / denom if denom > 0 else math.nan
    score["event_density_share"] = score["event_attention_density"] / denom if denom > 0 else math.nan

    dim_attention = score.get("appraisal_dimension_attention") or {}
    dim_density: dict[str, float] = {}
    for dim in APPRAISAL_DIMS:
        mass = score.get(f"appraisal_{dim}_attention", dim_attention.get(dim, math.nan))
        value = density(mass, dim_counts.get(dim))
        dim_density[dim] = value
        score[f"appraisal_{dim}_attention_density"] = value
    score["appraisal_dimension_attention_density"] = dim_density
    return score


def layer_span_metrics(
    attention: list[float],
    regions: dict[str, list[int]],
    dim_regions: dict[str, list[int]],
    layer_index: int,
) -> dict[str, Any]:
    event_attention = region_mass(attention, regions["event"])
    appraisal_attention = region_mass(attention, regions["appraisal"])
    question_attention = region_mass(attention, regions["question"])
    option_attention = region_mass(attention, regions["option"])
    other_attention = region_mass(attention, regions["other"])
    appraisal_dimension_attention = {
        dim: region_mass(attention, dim_regions[dim])
        for dim in APPRAISAL_DIMS
    }
    denom = event_attention + appraisal_attention
    out: dict[str, Any] = {
        "layer": layer_index,
        "event_attention": event_attention,
        "appraisal_attention": appraisal_attention,
        "question_attention": question_attention,
        "option_attention": option_attention,
        "other_attention": other_attention,
        "appraisal_dimension_attention": appraisal_dimension_attention,
        "appraisal_share": appraisal_attention / denom if denom > 0 else math.nan,
        "event_share": event_attention / denom if denom > 0 else math.nan,
        "attention_mass_total": event_attention
        + appraisal_attention
        + question_attention
        + option_attention
        + other_attention,
    }
    for dim in APPRAISAL_DIMS:
        out[f"appraisal_{dim}_attention"] = appraisal_dimension_attention[dim]
    return out


def add_layer_density_metrics(layer_metrics: dict[str, Any], span_counts: dict[str, int], dim_counts: dict[str, int]) -> dict[str, Any]:
    layer_metrics["span_token_counts"] = span_counts
    layer_metrics["appraisal_dimension_token_counts"] = dim_counts
    add_density_metrics(layer_metrics)
    layer_metrics.pop("span_token_counts", None)
    layer_metrics.pop("appraisal_dimension_token_counts", None)
    return layer_metrics


def average_metric_dict(rows: list[dict[str, Any]], name: str) -> dict[str, Any]:
    if not rows:
        return {}
    keys = [
        "event_attention",
        "appraisal_attention",
        "question_attention",
        "option_attention",
        "other_attention",
        "appraisal_share",
        "event_share",
        "event_attention_density",
        "appraisal_attention_density",
        "appraisal_density_share",
        "event_density_share",
    ]
    out: dict[str, Any] = {"band": name, "n_layers": len(rows)}
    for key in keys:
        vals = [float(row[key]) for row in rows if row.get(key) is not None and math.isfinite(float(row[key]))]
        out[key] = statistics.mean(vals) if vals else math.nan
    dim_attention: dict[str, float] = {}
    dim_density: dict[str, float] = {}
    for dim in APPRAISAL_DIMS:
        att_key = f"appraisal_{dim}_attention"
        den_key = f"appraisal_{dim}_attention_density"
        att_vals = [float(row[att_key]) for row in rows if row.get(att_key) is not None and math.isfinite(float(row[att_key]))]
        den_vals = [float(row[den_key]) for row in rows if row.get(den_key) is not None and math.isfinite(float(row[den_key]))]
        dim_attention[dim] = statistics.mean(att_vals) if att_vals else math.nan
        dim_density[dim] = statistics.mean(den_vals) if den_vals else math.nan
        out[att_key] = dim_attention[dim]
        out[den_key] = dim_density[dim]
    out["appraisal_dimension_attention"] = dim_attention
    out["appraisal_dimension_attention_density"] = dim_density
    return out


def layer_band_metrics(layer_rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    n_layers = len(layer_rows)
    if n_layers == 0:
        return {}
    third = n_layers // 3
    return {
        "early": average_metric_dict(layer_rows[:third], "early"),
        "middle": average_metric_dict(layer_rows[third : 2 * third], "middle"),
        "late": average_metric_dict(layer_rows[2 * third :], "late"),
        "last": average_metric_dict([layer_rows[-1]], "last"),
    }


def load_existing_ids(path: Path) -> set[str]:
    if not path.exists():
        return set()
    ids: set[str] = set()
    for row in read_jsonl(path):
        sid = row.get("sample_id")
        if sid is not None:
            ids.add(str(sid))
    return ids


def select_answer_token_index(
    tokenizer: Any,
    generated_ids: list[int],
    model_option: str | None = None,
    model_answer: str | None = None,
) -> int | None:
    if model_option is not None:
        option = model_option.upper()
        for idx, token_id in enumerate(generated_ids):
            token_text = tokenizer.decode([token_id], skip_special_tokens=True).strip()
            token_letters = re.sub(r"[^A-Za-z]+", "", token_text).upper()
            if token_letters == option:
                return idx
    if model_answer is not None:
        answer = model_answer.lower()
        for idx, token_id in enumerate(generated_ids):
            token_text = tokenizer.decode([token_id], skip_special_tokens=True).strip().lower()
            if token_text and token_text in answer:
                return idx
    for idx in range(len(generated_ids) - 1, -1, -1):
        token_id = generated_ids[idx]
        if token_id in set(tokenizer.all_special_ids):
            continue
        if tokenizer.decode([token_id], skip_special_tokens=True).strip():
            return idx
    return 0 if generated_ids else None


def load_hf_model(model_path: str, device_map: str | None):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_path, use_fast=True, trust_remote_code=True)
    if tokenizer.pad_token_id is None:
        tokenizer.pad_token = tokenizer.eos_token

    dtype = torch.bfloat16 if torch.cuda.is_available() else torch.float32
    kwargs: dict[str, Any] = {
        "torch_dtype": dtype,
        "trust_remote_code": True,
        "attn_implementation": "eager",
    }
    if device_map:
        kwargs["device_map"] = device_map

    model = AutoModelForCausalLM.from_pretrained(model_path, **kwargs)
    if not device_map:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        model.to(device)
    model.eval()
    return tokenizer, model


def model_device(model: Any):
    return next(model.parameters()).device


def score_attention_outputs(
    outputs: Any,
    query_idx: int,
    prompt_len: int,
    regions: dict[str, list[int]],
    dim_regions: dict[str, list[int]],
    span_counts: dict[str, int],
    dim_counts: dict[str, int],
    save_all_layers: bool,
    sample_id: str,
) -> tuple[list[dict[str, Any]], list[float], list[float]]:
    layers_to_score = range(len(outputs.attentions)) if save_all_layers else [len(outputs.attentions) - 1]
    layer_rows: list[dict[str, Any]] = []
    prompt_attention_mass_raw_by_layer: list[float] = []
    last_attention: list[float] | None = None

    for layer_idx in layers_to_score:
        layer_attention = outputs.attentions[layer_idx][0, :, query_idx, :prompt_len]
        attention = layer_attention.float().mean(dim=0).detach().cpu().tolist()
        prompt_attention_mass_raw = float(sum(attention))
        if prompt_attention_mass_raw <= 0:
            raise ValueError(f"zero prompt attention mass for {sample_id} layer={layer_idx}")
        # The analysis is defined over input/prompt tokens, so normalize away any
        # mass assigned to generated-side tokens in the forced full-sequence pass.
        attention = [float(value) / prompt_attention_mass_raw for value in attention]
        metrics = layer_span_metrics(attention, regions, dim_regions, layer_idx)
        add_layer_density_metrics(metrics, span_counts, dim_counts)
        layer_rows.append(metrics)
        prompt_attention_mass_raw_by_layer.append(prompt_attention_mass_raw)
        if layer_idx == len(outputs.attentions) - 1:
            last_attention = attention
        del layer_attention

    return layer_rows, prompt_attention_mass_raw_by_layer, last_attention if last_attention is not None else []


def add_neutral_baseline_metrics(
    score: dict[str, Any],
    neutral_last_metrics: dict[str, Any],
    neutral_prompt_attention_mass_raw: float,
    neutral_token_id: int,
    neutral_token_text: str,
    neutral_layer_rows: list[dict[str, Any]],
    neutral_prompt_attention_mass_raw_by_layer: list[float],
    save_all_layers: bool,
) -> None:
    score["neutral_baseline_token_id"] = neutral_token_id
    score["neutral_baseline_token_text"] = neutral_token_text
    score["neutral_prompt_attention_mass_raw"] = neutral_prompt_attention_mass_raw

    metric_keys = (
        "event_attention",
        "appraisal_attention",
        "question_attention",
        "option_attention",
        "other_attention",
        "appraisal_share",
        "event_share",
        "event_attention_density",
        "appraisal_attention_density",
        "question_attention_density",
        "option_attention_density",
        "other_attention_density",
        "appraisal_density_share",
        "event_density_share",
    )
    for key in metric_keys:
        score[f"neutral_{key}"] = neutral_last_metrics.get(key)
        if key in score and neutral_last_metrics.get(key) is not None:
            score[f"delta_{key}"] = float(score[key]) - float(neutral_last_metrics[key])

    neutral_dim_attention = neutral_last_metrics.get("appraisal_dimension_attention") or {}
    neutral_dim_density = neutral_last_metrics.get("appraisal_dimension_attention_density") or {}
    score["neutral_appraisal_dimension_attention"] = neutral_dim_attention
    score["neutral_appraisal_dimension_attention_density"] = neutral_dim_density
    delta_dim_attention: dict[str, float] = {}
    delta_dim_density: dict[str, float] = {}
    for dim in APPRAISAL_DIMS:
        att_key = f"appraisal_{dim}_attention"
        den_key = f"appraisal_{dim}_attention_density"
        neutral_att = float(neutral_last_metrics.get(att_key, math.nan))
        neutral_den = float(neutral_last_metrics.get(den_key, math.nan))
        score[f"neutral_{att_key}"] = neutral_att
        score[f"neutral_{den_key}"] = neutral_den
        score[f"delta_{att_key}"] = float(score.get(att_key, math.nan)) - neutral_att
        score[f"delta_{den_key}"] = float(score.get(den_key, math.nan)) - neutral_den
        delta_dim_attention[dim] = score[f"delta_{att_key}"]
        delta_dim_density[dim] = score[f"delta_{den_key}"]
    score["delta_appraisal_dimension_attention"] = delta_dim_attention
    score["delta_appraisal_dimension_attention_density"] = delta_dim_density

    if save_all_layers:
        score["neutral_prompt_attention_mass_raw_by_layer"] = neutral_prompt_attention_mass_raw_by_layer
        score["neutral_layer_span_attention"] = neutral_layer_rows
        neutral_bands = layer_band_metrics(neutral_layer_rows)
        score["neutral_layer_band_attention"] = neutral_bands
        delta_layer_rows: list[dict[str, Any]] = []
        for task_layer, neutral_layer in zip(score.get("layer_span_attention", []), neutral_layer_rows):
            delta_layer = {"layer": task_layer["layer"]}
            for key in metric_keys:
                if key in task_layer and key in neutral_layer:
                    delta_layer[f"delta_{key}"] = float(task_layer[key]) - float(neutral_layer[key])
            for dim in APPRAISAL_DIMS:
                for key in (f"appraisal_{dim}_attention", f"appraisal_{dim}_attention_density"):
                    if key in task_layer and key in neutral_layer:
                        delta_layer[f"delta_{key}"] = float(task_layer[key]) - float(neutral_layer[key])
            delta_layer_rows.append(delta_layer)
        score["delta_layer_span_attention"] = delta_layer_rows

        for band_name, band in score.get("layer_band_attention", {}).items():
            neutral_band = neutral_bands.get(band_name, {})
            for key in (
                "event_attention",
                "appraisal_attention",
                "appraisal_share",
                "event_attention_density",
                "appraisal_attention_density",
                "appraisal_density_share",
            ):
                if key in band and key in neutral_band:
                    score[f"{band_name}_neutral_{key}"] = neutral_band.get(key)
                    score[f"{band_name}_delta_{key}"] = float(band[key]) - float(neutral_band[key])


def generate_and_score_one(
    row: dict[str, Any],
    tokenizer: Any,
    model: Any,
    max_new_tokens: int,
    save_token_attention_dir: Path | None = None,
    save_all_layers: bool = False,
    save_neutral_baseline: bool = False,
    neutral_baseline_token: str = ".",
) -> tuple[dict[str, Any], dict[str, Any]]:
    import torch

    rendered_prompt = render_qwen3_nonthinking_prompt(row["prompt_text"])
    spans = locate_prompt_spans(rendered_prompt)
    encoded = tokenizer(
        rendered_prompt,
        add_special_tokens=False,
        return_offsets_mapping=True,
        return_tensors="pt",
    )
    offsets = [(int(a), int(b)) for a, b in encoded.pop("offset_mapping")[0].tolist()]
    regions = token_regions(offsets, spans)
    dim_regions = appraisal_dimension_token_regions(offsets, spans)
    prompt_len = int(encoded["input_ids"].shape[1])
    if prompt_len == 0:
        raise ValueError(f"empty prompt for {row['sample_id']}")
    if not regions["event"] or not regions["appraisal"]:
        raise ValueError(f"empty event/appraisal token span for {row['sample_id']}")
    missing_dims = [dim for dim, indices in dim_regions.items() if not indices]
    if missing_dims:
        raise ValueError(f"empty appraisal dimension spans for {row['sample_id']}: {missing_dims}")
    span_counts = {name: len(indices) for name, indices in regions.items()}
    dim_counts = {dim: len(indices) for dim, indices in dim_regions.items()}
    prompt_ids = encoded["input_ids"][0].tolist()

    device = model_device(model)
    encoded = {k: v.to(device) for k, v in encoded.items()}
    with torch.inference_mode():
        generated = model.generate(
            **encoded,
            do_sample=False,
            max_new_tokens=max_new_tokens,
            pad_token_id=tokenizer.pad_token_id,
            eos_token_id=tokenizer.eos_token_id,
        )

    full_ids = generated[0].tolist()
    generated_ids = full_ids[prompt_len:]
    raw_output = tokenizer.decode(generated_ids, skip_special_tokens=True).strip()
    model_option, model_answer = parse_model_answer(raw_output)
    gold = row["gold_emotion"]
    event_default = row["event_default_emotion"]
    group = analysis_group(row["condition"], model_answer, gold, event_default)
    is_correct = model_answer == gold

    answer_rel_idx = select_answer_token_index(tokenizer, generated_ids, model_option=model_option, model_answer=model_answer)
    if answer_rel_idx is None:
        raise ValueError(f"no generated answer token for {row['sample_id']}")
    query_idx = prompt_len + answer_rel_idx

    forced_ids = torch.tensor([full_ids], dtype=torch.long, device=device)
    forced_mask = torch.ones_like(forced_ids, device=device)
    with torch.inference_mode():
        outputs = model(
            input_ids=forced_ids,
            attention_mask=forced_mask,
            output_attentions=True,
            use_cache=False,
        )
    layer_rows, prompt_attention_mass_raw_by_layer, attention = score_attention_outputs(
        outputs=outputs,
        query_idx=query_idx,
        prompt_len=prompt_len,
        regions=regions,
        dim_regions=dim_regions,
        span_counts=span_counts,
        dim_counts=dim_counts,
        save_all_layers=save_all_layers,
        sample_id=row["sample_id"],
    )
    last_metrics = layer_rows[-1]
    prompt_attention_mass_raw = prompt_attention_mass_raw_by_layer[-1]
    del outputs, forced_ids, forced_mask, generated
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
    gc.collect()

    event_attention = last_metrics["event_attention"]
    appraisal_attention = last_metrics["appraisal_attention"]
    question_attention = last_metrics["question_attention"]
    option_attention = last_metrics["option_attention"]
    other_attention = last_metrics["other_attention"]
    appraisal_dimension_attention = last_metrics["appraisal_dimension_attention"]
    appraisal_share = last_metrics["appraisal_share"]
    event_share = last_metrics["event_share"]

    prediction = {
        "sample_id": row["sample_id"],
        "condition": row["condition"],
        "gold_emotion": gold,
        "event_default_emotion": event_default,
        "model_answer": model_answer,
        "model_option": model_option,
        "raw_output": raw_output,
        "is_correct": is_correct,
        "analysis_group": group,
    }
    score = {
        "sample_id": row["sample_id"],
        "analysis_group": group,
        "condition": row["condition"],
        "gold_emotion": gold,
        "event_default_emotion": event_default,
        "event_attention": event_attention,
        "appraisal_attention": appraisal_attention,
        "question_attention": question_attention,
        "option_attention": option_attention,
        "other_attention": other_attention,
        "appraisal_dimension_attention": appraisal_dimension_attention,
        "appraisal_share": appraisal_share,
        "event_share": event_share,
        "attention_mass_total": event_attention
        + appraisal_attention
        + question_attention
        + option_attention
        + other_attention,
        "prompt_attention_mass_raw": prompt_attention_mass_raw,
        "prompt_token_count": prompt_len,
        "generated_token_count": len(generated_ids),
        "answer_token_index": query_idx,
        "answer_token_text": tokenizer.decode([full_ids[query_idx]], skip_special_tokens=False),
        "span_token_counts": span_counts,
        "appraisal_dimension_token_counts": dim_counts,
        "label_leak_terms": row.get("label_leak_terms", []),
    }
    for dim in APPRAISAL_DIMS:
        score[f"appraisal_{dim}_attention"] = appraisal_dimension_attention[dim]
    add_density_metrics(score)
    if save_all_layers:
        score["num_attention_layers"] = len(layer_rows)
        score["prompt_attention_mass_raw_by_layer"] = prompt_attention_mass_raw_by_layer
        score["layer_span_attention"] = layer_rows
        bands = layer_band_metrics(layer_rows)
        score["layer_band_attention"] = bands
        for band_name, band in bands.items():
            for key in (
                "event_attention",
                "appraisal_attention",
                "appraisal_share",
                "event_attention_density",
                "appraisal_attention_density",
                "appraisal_density_share",
            ):
                score[f"{band_name}_{key}"] = band.get(key)

    if save_neutral_baseline:
        neutral_ids = tokenizer(neutral_baseline_token, add_special_tokens=False)["input_ids"]
        if not neutral_ids:
            raise ValueError(f"neutral baseline token produced no token ids: {neutral_baseline_token!r}")
        neutral_token_id = int(neutral_ids[0])
        neutral_full_ids = torch.tensor([prompt_ids + [neutral_token_id]], dtype=torch.long, device=device)
        neutral_mask = torch.ones_like(neutral_full_ids, device=device)
        neutral_query_idx = prompt_len
        with torch.inference_mode():
            neutral_outputs = model(
                input_ids=neutral_full_ids,
                attention_mask=neutral_mask,
                output_attentions=True,
                use_cache=False,
            )
        neutral_layer_rows, neutral_raw_by_layer, _ = score_attention_outputs(
            outputs=neutral_outputs,
            query_idx=neutral_query_idx,
            prompt_len=prompt_len,
            regions=regions,
            dim_regions=dim_regions,
            span_counts=span_counts,
            dim_counts=dim_counts,
            save_all_layers=save_all_layers,
            sample_id=f"{row['sample_id']}::neutral",
        )
        add_neutral_baseline_metrics(
            score=score,
            neutral_last_metrics=neutral_layer_rows[-1],
            neutral_prompt_attention_mass_raw=neutral_raw_by_layer[-1],
            neutral_token_id=neutral_token_id,
            neutral_token_text=tokenizer.decode([neutral_token_id], skip_special_tokens=False),
            neutral_layer_rows=neutral_layer_rows,
            neutral_prompt_attention_mass_raw_by_layer=neutral_raw_by_layer,
            save_all_layers=save_all_layers,
        )
        del neutral_outputs, neutral_full_ids, neutral_mask
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
        gc.collect()

    if save_token_attention_dir is not None:
        save_token_attention_dir.mkdir(parents=True, exist_ok=True)
        token_records = []
        input_ids = full_ids[:prompt_len]
        index_region = {}
        index_dimension = {}
        for region, indices in regions.items():
            for idx in indices:
                index_region[idx] = region
        for dim, indices in dim_regions.items():
            for idx in indices:
                index_dimension[idx] = dim
        for idx, token_id in enumerate(input_ids):
            token_records.append(
                {
                    "token_index": idx,
                    "token_id": token_id,
                    "token_text": tokenizer.decode([token_id], skip_special_tokens=False),
                    "attention": float(attention[idx]),
                    "region": index_region.get(idx, "other"),
                    "appraisal_dimension": index_dimension.get(idx),
                }
            )
        token_path = save_token_attention_dir / f"{row['sample_id']}.json"
        token_path.write_text(json.dumps(token_records, ensure_ascii=False, indent=2), encoding="utf-8")
        score["token_attention_path"] = str(token_path)

    return prediction, score


def run_attention(args: argparse.Namespace, input_rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    tokenizer, model = load_hf_model(args.model_path, args.device_map)
    existing = load_existing_ids(args.attention_scores_file) if args.resume else set()
    predictions: list[dict[str, Any]] = []
    scores: list[dict[str, Any]] = []

    pred_mode = "a" if args.resume and args.predictions_file.exists() else "w"
    score_mode = "a" if args.resume and args.attention_scores_file.exists() else "w"
    args.predictions_file.parent.mkdir(parents=True, exist_ok=True)
    args.attention_scores_file.parent.mkdir(parents=True, exist_ok=True)
    token_dir = args.output_dir / "token_attention" if args.save_token_attention else None

    with args.predictions_file.open(pred_mode, encoding="utf-8", buffering=1) as pred_f, args.attention_scores_file.open(
        score_mode, encoding="utf-8", buffering=1
    ) as score_f:
        for i, row in enumerate(input_rows, 1):
            sid = str(row["sample_id"])
            if sid in existing:
                continue
            prediction, score = generate_and_score_one(
                row,
                tokenizer=tokenizer,
                model=model,
                max_new_tokens=args.max_new_tokens,
                save_token_attention_dir=token_dir,
                save_all_layers=args.save_all_layers,
                save_neutral_baseline=args.save_neutral_baseline,
                neutral_baseline_token=args.neutral_baseline_token,
            )
            pred_f.write(json.dumps(prediction, ensure_ascii=False) + "\n")
            score_f.write(json.dumps(score, ensure_ascii=False) + "\n")
            predictions.append(prediction)
            scores.append(score)
            if i == 1 or i % args.progress_every == 0:
                print(
                    f"processed {i}/{len(input_rows)}: {sid} -> {prediction['model_answer']} ({prediction['analysis_group']})",
                    flush=True,
                )

    all_predictions = read_jsonl(args.predictions_file)
    all_scores = read_jsonl(args.attention_scores_file)
    return all_predictions, all_scores


def summarize_scores(scores: list[dict[str, Any]], output_path: Path) -> list[dict[str, Any]]:
    scores = [add_density_metrics(dict(row)) for row in scores]
    metrics = (
        "event_attention",
        "appraisal_attention",
        "appraisal_share",
        "event_attention_density",
        "appraisal_attention_density",
        "appraisal_density_share",
        "delta_event_attention_density",
        "delta_appraisal_attention_density",
        "delta_appraisal_density_share",
        *(f"appraisal_{dim}_attention" for dim in APPRAISAL_DIMS),
        *(f"appraisal_{dim}_attention_density" for dim in APPRAISAL_DIMS),
        *(f"{band}_{metric}" for band in ("early", "middle", "late", "last") for metric in (
            "event_attention",
            "appraisal_attention",
            "appraisal_share",
            "event_attention_density",
            "appraisal_attention_density",
            "appraisal_density_share",
        )),
        *(f"{band}_delta_{metric}" for band in ("early", "middle", "late", "last") for metric in (
            "event_attention_density",
            "appraisal_attention_density",
            "appraisal_density_share",
        )),
    )
    groups = sorted({str(row["analysis_group"]) for row in scores})
    preferred = ["congruent-pass", "incongruent-pass", "incongruent-fail-default", "other"]
    groups = [g for g in preferred if g in groups] + [g for g in groups if g not in preferred]
    summary: list[dict[str, Any]] = []

    for group in groups:
        rows = [row for row in scores if row.get("analysis_group") == group]
        out: dict[str, Any] = {"analysis_group": group, "n": len(rows)}
        for metric in metrics:
            vals = [float(row[metric]) for row in rows if row.get(metric) is not None and not math.isnan(float(row[metric]))]
            out[f"mean_{metric}"] = statistics.mean(vals) if vals else math.nan
            out[f"std_{metric}"] = statistics.stdev(vals) if len(vals) > 1 else 0.0
        summary.append(out)

    fieldnames = [
        "analysis_group",
        "n",
    ]
    for metric in metrics:
        fieldnames.extend([f"mean_{metric}", f"std_{metric}"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for row in summary:
            writer.writerow({field: row.get(field, "") for field in fieldnames})
    return summary


def rewrite_scores_with_density(scores_path: Path, summary_path: Path) -> list[dict[str, Any]]:
    scores = [add_density_metrics(row) for row in read_jsonl(scores_path)]
    write_jsonl(scores_path, scores)
    return summarize_scores(scores, summary_path)


def plot_bar(summary: list[dict[str, Any]], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(out_path.parent / ".matplotlib"))
    import matplotlib.pyplot as plt
    import numpy as np

    groups = [g for g in ("congruent-pass", "incongruent-pass") if any(row["analysis_group"] == g for row in summary)]
    if not groups:
        return
    metrics = ("event_attention", "appraisal_attention", "appraisal_share")
    labels = ("Event attention", "Appraisal attention", "Appraisal share")
    colors = ("#2563eb", "#7c3aed", "#0891b2")
    x = np.arange(len(groups), dtype=float)
    width = 0.24

    fig, ax = plt.subplots(figsize=(7.2, 4.4), dpi=150)
    by_group = {row["analysis_group"]: row for row in summary}
    for i, (metric, label, color) in enumerate(zip(metrics, labels, colors)):
        values = [float(by_group[g].get(f"mean_{metric}", 0.0)) for g in groups]
        ax.bar(x + (i - 1) * width, values, width, label=label, color=color, edgecolor="#ffffff", linewidth=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels(groups)
    ax.set_ylim(0, 1)
    ax.set_ylabel("Mean attention mass / share")
    ax.set_title("Span-Level Attention by Analysis Group")
    ax.legend(fontsize=8)
    ax.grid(axis="y", color="#e2e8f0")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_scatter(scores: list[dict[str, Any]], out_path: Path) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(out_path.parent / ".matplotlib"))
    import matplotlib.pyplot as plt

    colors = {
        "congruent-pass": "#2563eb",
        "incongruent-pass": "#7c3aed",
        "incongruent-fail-default": "#ea580c",
        "other": "#64748b",
    }
    fig, ax = plt.subplots(figsize=(6.2, 5.2), dpi=150)
    for group, color in colors.items():
        rows = [row for row in scores if row.get("analysis_group") == group]
        if not rows:
            continue
        ax.scatter(
            [float(row["event_attention"]) for row in rows],
            [float(row["appraisal_attention"]) for row in rows],
            s=24,
            alpha=0.72,
            label=f"{group} (n={len(rows)})",
            color=color,
            edgecolors="none",
        )
    ax.set_xlabel("Event attention")
    ax.set_ylabel("Appraisal attention")
    ax.set_title("Event vs Appraisal Attention")
    ax.grid(color="#e2e8f0")
    ax.legend(fontsize=8)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    fig.tight_layout()
    fig.savefig(out_path, bbox_inches="tight")
    plt.close(fig)


def plot_case_heatmaps(scores: list[dict[str, Any]], out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(out_dir.parent / ".matplotlib"))
    import matplotlib.pyplot as plt
    import numpy as np

    candidates: list[tuple[str, dict[str, Any]]] = []
    congruent = [row for row in scores if row.get("analysis_group") == "congruent-pass" and row.get("token_attention_path")]
    if congruent:
        candidates.append(("congruent_event_dominant", max(congruent, key=lambda r: float(r["event_share"]))))
    incongruent = [row for row in scores if row.get("analysis_group") == "incongruent-pass" and row.get("token_attention_path")]
    if incongruent:
        candidates.append(("incongruent_appraisal_reliant", max(incongruent, key=lambda r: float(r["appraisal_share"]))))
    fail_default = [
        row for row in scores if row.get("analysis_group") == "incongruent-fail-default" and row.get("token_attention_path")
    ]
    if fail_default:
        candidates.append(("incongruent_fail_default", max(fail_default, key=lambda r: float(r["event_share"]))))

    for label, row in candidates:
        token_rows = json.loads(Path(row["token_attention_path"]).read_text(encoding="utf-8"))
        top = sorted(token_rows, key=lambda r: float(r["attention"]), reverse=True)[:120]
        top = sorted(top, key=lambda r: int(r["token_index"]))
        values = np.array([[float(r["attention"]) for r in top]])
        labels = [str(r["token_text"]).replace("\n", "\\n")[:12] for r in top]
        fig, ax = plt.subplots(figsize=(max(8, len(top) * 0.16), 2.4), dpi=150)
        ax.imshow(values, aspect="auto", cmap="viridis")
        ax.set_yticks([])
        ax.set_xticks(range(len(labels)))
        ax.set_xticklabels(labels, rotation=90, fontsize=6)
        ax.set_title(f"{label}: {row['sample_id']}")
        fig.tight_layout()
        fig.savefig(out_dir / f"{label}_{row['sample_id']}.png", bbox_inches="tight")
        plt.close(fig)


def validate_rows(input_rows: list[dict[str, Any]], scores: list[dict[str, Any]] | None = None) -> list[str]:
    warnings: list[str] = []
    leak_count = sum(1 for row in input_rows if row.get("label_leak_terms"))
    if leak_count:
        warnings.append(f"{leak_count} input rows contain emotion-label terms in appraisal_text.")
    for row in input_rows:
        if not row.get("event_text") or not row.get("appraisal_text"):
            warnings.append(f"{row.get('sample_id')}: empty event_text or appraisal_text.")
    if scores is not None:
        for row in scores:
            total = float(row.get("attention_mass_total", math.nan))
            if not math.isfinite(total) or abs(total - 1.0) > 0.02:
                warnings.append(f"{row.get('sample_id')}: attention regions sum to {total:.4f}.")
            counts = row.get("span_token_counts") or {}
            if counts.get("event", 0) <= 0 or counts.get("appraisal", 0) <= 0:
                warnings.append(f"{row.get('sample_id')}: empty event/appraisal token span.")
    return warnings


def check_token_spans(input_rows: list[dict[str, Any]], model_path: str, limit: int | None = None) -> None:
    from transformers import AutoTokenizer

    tokenizer = AutoTokenizer.from_pretrained(model_path, use_fast=True, trust_remote_code=True)
    rows = input_rows[:limit] if limit is not None else input_rows
    for row in rows:
        rendered_prompt = render_qwen3_nonthinking_prompt(row["prompt_text"])
        spans = locate_prompt_spans(rendered_prompt)
        encoded = tokenizer(
            rendered_prompt,
            add_special_tokens=False,
            return_offsets_mapping=True,
            return_tensors="pt",
        )
        offsets = [(int(a), int(b)) for a, b in encoded["offset_mapping"][0].tolist()]
        regions = token_regions(offsets, spans)
        dim_regions = appraisal_dimension_token_regions(offsets, spans)
        missing = [name for name in ("event", "appraisal", "question", "option") if not regions[name]]
        missing.extend([f"appraisal_dim_{dim}" for dim, indices in dim_regions.items() if not indices])
        if missing:
            raise ValueError(f"{row['sample_id']}: empty token regions: {missing}")
    print(f"Token span check passed for {len(rows)} rows.", flush=True)


def parse_args() -> argparse.Namespace:
    root = repo_root()
    default_model_root = Path(os.environ.get("MODEL_ROOT", str(root / "models")))
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--typical-scenarios", type=Path, default=root / "output/seed2scenario/scenarios.jsonl")
    p.add_argument("--atypical-scenarios", type=Path, default=root / "atypical/dialog/combined_scenarios.jsonl")
    p.add_argument("--input-file", type=Path, default=root / "attention_analysis/input/structured_event_appraisal.jsonl")
    p.add_argument("--output-dir", type=Path, default=root / "output/attention_analysis/qwen3_8b_nonthinking")
    p.add_argument("--model-path", type=str, default=str(default_model_root / "Qwen3-8B"))
    p.add_argument("--device-map", type=str, default="auto", help="HF device_map; use empty string to disable.")
    p.add_argument("--limit-per-condition", type=int, default=None)
    p.add_argument("--limit-total", type=int, default=None, help="Keep only the first N rows after input loading/building.")
    p.add_argument(
        "--condition",
        choices=("congruent", "incongruent"),
        default=None,
        help="Optionally keep only one condition after input loading/building.",
    )
    p.add_argument("--exclude-flagged", action="store_true")
    p.add_argument("--allow-gold-label-leaks", action="store_true")
    p.add_argument("--build-only", action="store_true")
    p.add_argument("--check-spans-only", action="store_true")
    p.add_argument("--postprocess-only", action="store_true", help="Only add derived metrics and rewrite summaries from existing scores.")
    p.add_argument("--check-span-limit", type=int, default=50)
    p.add_argument("--use-existing-input", action="store_true")
    p.add_argument("--resume", action="store_true")
    p.add_argument("--max-new-tokens", type=int, default=32)
    p.add_argument("--progress-every", type=int, default=20)
    p.add_argument("--save-token-attention", action="store_true")
    p.add_argument("--save-all-layers", action="store_true", help="Save span attention metrics for every transformer layer.")
    p.add_argument("--save-neutral-baseline", action="store_true", help="Compute a fixed-token neutral baseline and task-minus-baseline deltas.")
    p.add_argument("--neutral-baseline-token", type=str, default=".", help="Literal text used for the neutral baseline query token.")
    p.add_argument("--case-heatmaps", action="store_true")
    args = p.parse_args()
    if args.device_map == "":
        args.device_map = None
    args.predictions_file = args.output_dir / "predictions.jsonl"
    args.attention_scores_file = args.output_dir / "attention_scores.jsonl"
    args.summary_file = args.output_dir / "summary_by_group.csv"
    args.bar_plot_file = args.output_dir / "bar_attention_by_group.png"
    args.scatter_plot_file = args.output_dir / "scatter_event_vs_appraisal.png"
    args.heatmap_dir = args.output_dir / "case_heatmaps"
    return args


def main() -> None:
    args = parse_args()
    if args.use_existing_input:
        input_rows = read_jsonl(args.input_file)
    else:
        input_rows = build_input_rows(
            typical_path=args.typical_scenarios,
            atypical_path=args.atypical_scenarios,
            limit_per_condition=args.limit_per_condition,
            exclude_flagged=args.exclude_flagged,
            allow_gold_label_leaks=args.allow_gold_label_leaks,
        )
        n = write_jsonl(args.input_file, input_rows)
        print(f"Wrote {n} structured input rows -> {args.input_file}", flush=True)
    if args.limit_total is not None:
        input_rows = input_rows[: max(0, args.limit_total)]
    if args.condition is not None:
        input_rows = [row for row in input_rows if row.get("condition") == args.condition]
        print(f"Filtered to condition={args.condition}: {len(input_rows)} rows", flush=True)

    warnings = validate_rows(input_rows)
    for warning in warnings[:20]:
        print(f"[warn] {warning}", flush=True)
    if len(warnings) > 20:
        print(f"[warn] ... {len(warnings) - 20} additional validation warnings", flush=True)

    if args.build_only:
        return
    if args.check_spans_only:
        check_token_spans(input_rows, args.model_path, limit=args.check_span_limit)
        return
    if args.postprocess_only:
        scores = read_jsonl(args.attention_scores_file)
        rewrite_scores_with_density(args.attention_scores_file, args.summary_file)
        scores = read_jsonl(args.attention_scores_file)
        summary = summarize_scores(scores, args.summary_file)
        plot_bar(summary, args.bar_plot_file)
        plot_scatter(scores, args.scatter_plot_file)
        print(f"Postprocessed density metrics -> {args.attention_scores_file}", flush=True)
        print(f"Rewrote summary -> {args.summary_file}", flush=True)
        return

    predictions, scores = run_attention(args, input_rows)
    summary = summarize_scores(scores, args.summary_file)
    plot_bar(summary, args.bar_plot_file)
    plot_scatter(scores, args.scatter_plot_file)
    if args.case_heatmaps:
        plot_case_heatmaps(scores, args.heatmap_dir)

    for warning in validate_rows(input_rows, scores)[:20]:
        print(f"[warn] {warning}", flush=True)
    print(f"Wrote predictions -> {args.predictions_file}", flush=True)
    print(f"Wrote attention scores -> {args.attention_scores_file}", flush=True)
    print(f"Wrote summary -> {args.summary_file}", flush=True)
    print(f"Wrote plots -> {args.bar_plot_file}, {args.scatter_plot_file}", flush=True)


if __name__ == "__main__":
    main()

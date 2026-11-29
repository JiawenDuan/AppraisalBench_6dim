# Span-Level Attention Analysis

This experiment compares Qwen3-8B non-thinking attention over structured
`Event` and `Appraisal` spans for pooled congruent and incongruent samples.

## Quick Checks

Build a small structured-input sample:

```bash
conda run -n appbench --no-capture-output python attention_analysis/run_span_attention.py \
  --build-only \
  --limit-per-condition 5 \
  --input-file attention_analysis/input/test_structured_event_appraisal.jsonl
```

Check tokenizer span alignment without loading the model:

```bash
conda run -n appbench --no-capture-output python attention_analysis/run_span_attention.py \
  --use-existing-input \
  --input-file attention_analysis/input/test_structured_event_appraisal.jsonl \
  --check-spans-only \
  --check-span-limit 10
```

## Full Run

Submit separate congruent/incongruent Slurm jobs with timestamped output and all-layer span metrics:

```bash
bash run_tasks/submit_span_attention_qwen3_8b.sh \
  --timestamp-output \
  --save-all-layers
```

Preview the Slurm commands without submitting:

```bash
bash run_tasks/submit_span_attention_qwen3_8b.sh \
  --dry-run \
  --timestamp-output \
  --save-all-layers
```

All-layer outputs are written under:

```text
output/attention_analysis/qwen3-8b-YYYYMMDD-HHMM/congruent/
output/attention_analysis/qwen3-8b-YYYYMMDD-HHMM/incongruent/
```

For each sample, `attention_scores.jsonl` includes `layer_span_attention` with
36 layer records and `layer_band_attention` for `early`, `middle`, `late`, and
`last`.

Single-process run:

```bash
conda run -n appbench --no-capture-output python attention_analysis/run_span_attention.py \
  --model-path models/Qwen3-8B \
  --save-token-attention \
  --case-heatmaps
```

To bind the run to a specific GPU, prefix the command, for example:

```bash
CUDA_VISIBLE_DEVICES=0 conda run -n appbench --no-capture-output python attention_analysis/run_span_attention.py \
  --model-path models/Qwen3-8B \
  --resume
```

The default outputs are written under:

```text
output/attention_analysis/qwen3_8b_nonthinking/
```

Key files:

- `predictions.jsonl`
- `attention_scores.jsonl`
- `summary_by_group.csv`
- `bar_attention_by_group.png`
- `scatter_event_vs_appraisal.png`

By default, rows whose `appraisal_text` directly contains the gold emotion
label are excluded. Rows containing other emotion labels are retained but
reported as validation warnings.

Attention masses are normalized over prompt/input tokens before span
aggregation, so `event + appraisal + question + option + other` sums to 1 for
each sample.

The `Appraisal` section is split into six blocks:

- `Attention`
- `Certainty`
- `Effort`
- `Pleasantness`
- `Responsibility Control`
- `Circumstance`

`attention_scores.jsonl` records both the total `appraisal_attention` and the
six dimension-level fields, for example `appraisal_attention_attention`,
`appraisal_certainty_attention`, and `appraisal_responsibility_control_attention`.

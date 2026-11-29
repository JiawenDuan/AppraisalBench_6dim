## Anonymous Repository

This repository contains the code and selected data artifacts for an anonymous paper submission on appraisal-based emotion reasoning and evaluation.

The public submission version intentionally omits identifying metadata, local machine paths, private checkpoints, logs, and large generated outputs. Additional documentation and provenance details can be restored after review.

## Repository Layout

- `appraisal_recovery_training/`: training and holdout-evaluation scripts
- `run_tasks/`: evaluation entrypoints and Slurm helpers
- `attention_analysis/`: attention-based analysis utilities
- `seed2scenario/`: scenario generation pipeline
- `dataset/`, `emotion_appraisal_corpus.tsv`, `original_corpus.tsv`: source data artifacts used by the project

## Environment

These scripts assume a Python environment with the project dependencies installed and, for cluster jobs, a conda environment named `appbench` by default. You can override the conda environment with:

```bash
export CONDA_ENV_NAME=your_env_name
```

Model paths are configurable through environment variables such as `MODEL_ROOT`, `BASE_MODEL`, `QWEN_MODEL`, and `MODEL_PATH`. The submission version avoids machine-specific absolute paths.

## Notes

- Large model checkpoints and generated outputs are excluded from version control.
- If a script expects files under `models/`, set the corresponding environment variable to your local model directory before running it.

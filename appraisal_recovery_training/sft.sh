#!/usr/bin/env bash
set -euo pipefail

export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES:-0}"
export PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR"
REPO_ROOT="$(cd "$PROJECT_ROOT/.." && pwd)"
MODEL_ROOT="${MODEL_ROOT:-$REPO_ROOT/models}"

cd "$PROJECT_ROOT"

student_model="${STUDENT_MODEL:-Qwen3-8B}"
DATA_PATH="${DATA_PATH:-$PROJECT_ROOT/data/appraisal_recovery_sft/train_dialog_question_to_appraisal.json}"
OUTPUT_DIR="${OUTPUT_DIR:-$PROJECT_ROOT/checkpoints/art-sft-${student_model}-task2-5of8}"

python fastchat/finetune.py \
    --model_name_or_path "$MODEL_ROOT/$student_model" \
    --data_path "$DATA_PATH" \
    --output_dir "$OUTPUT_DIR" \
    --num_train_epochs "${NUM_TRAIN_EPOCHS:-3}" \
    --max_steps "${MAX_STEPS:--1}" \
    --per_device_train_batch_size "${PER_DEVICE_TRAIN_BATCH_SIZE:-2}" \
    --per_device_eval_batch_size "${PER_DEVICE_EVAL_BATCH_SIZE:-2}" \
    --gradient_accumulation_steps "${GRADIENT_ACCUMULATION_STEPS:-8}" \
    --learning_rate "${LEARNING_RATE:-2e-5}" \
    --weight_decay "${WEIGHT_DECAY:-0.01}" \
    --warmup_ratio "${WARMUP_RATIO:-0.03}" \
    --lr_scheduler_type linear \
    --logging_steps "${LOGGING_STEPS:-10}" \
    --save_steps "${SAVE_STEPS:-100}" \
    --save_total_limit "${SAVE_TOTAL_LIMIT:-10}" \
    --fp16 True \
    --gradient_checkpointing True \
    --cutoff_len "${CUTOFF_LEN:-2048}" \
    --template_name vicuna_v1.1 \
    --lora_r "${LORA_R:-8}" \
    --lora_alpha "${LORA_ALPHA:-16}" \
    --lora_dropout "${LORA_DROPOUT:-0.05}" \
    --lora_target_modules q_proj v_proj \
    --cache_path "$PROJECT_ROOT/caches"
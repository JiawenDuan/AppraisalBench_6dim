# !/bin/bash

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODEL_ROOT="${MODEL_ROOT:-$ROOT/models}"

dataset="light"
#dataset="topdial"

#model_name="llama-7b-hf"
#model_name="vicuna-7b-v1.3"
#model_name="Llama-2-7b-chat-hf"
model_name="Mistral-7B-v0.1"

deepspeed --master_port=29400 --include="localhost:5,6" src/fastchat/finetune.py \
    --model_name_or_path "${MODEL_ROOT}/${model_name}" \
    --data_path data/${dataset}/data_fmt_dialog/train.json \
    --cutoff_len 1024 \
    --template_name "vicuna_v1.1" \
    --output_dir logs/${dataset}/base_${model_name} \
    --per_device_train_batch_size 1 \
    --per_device_eval_batch_size 1 \
    --gradient_accumulation_steps 16 \
    --gradient_checkpointing False \
    --num_train_epochs 3 \
    --evaluation_strategy "no" \
    --learning_rate 2e-5 \
    --weight_decay 0. \
    --warmup_ratio 0.03 \
    --fp16 True \
    --bf16 False \
    --lr_scheduler_type "cosine" \
    --logging_steps 10 \
    --save_strategy "steps" \
    --save_steps 500 \
    --save_total_limit 3 \
    --lora_r 8 \
    --lora_alpha 16 \
    --lora_dropout 0.05 \
    --q_lora false \
    --deepspeed config/deepspeed_config_s2.json

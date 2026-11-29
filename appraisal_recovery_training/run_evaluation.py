#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from pathlib import Path


def env(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


def env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "y", "on"}


def read_jsonl(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def require_file(path: Path) -> None:
    if not path.is_file():
        raise SystemExit(f"Missing file: {path}")


def require_dir(path: Path) -> None:
    if not path.is_dir():
        raise SystemExit(f"Missing directory: {path}")


def rel_path(path: Path, repo_root: Path) -> str:
    return str(path.resolve().relative_to(repo_root.resolve()))


def prepare_split(
    split_name: str,
    emotion_file: Path,
    appraisal_file: Path,
    appraisal_source: Path,
    output_dir: Path,
) -> None:
    emotion_rows = read_jsonl(emotion_file)
    appraisal_rows = read_jsonl(appraisal_file)
    source_rows = read_jsonl(appraisal_source) if appraisal_source.exists() else []

    source_appraisals: dict[str, dict] = {}
    for row in source_rows:
        sid = str(row.get("id", "")).strip()
        appraisals = row.get("appraisals")
        if sid and isinstance(appraisals, dict):
            source_appraisals[sid] = appraisals

    dialogs: list[dict] = []
    scenarios: list[dict] = []
    seen: set[str] = set()
    for row in emotion_rows:
        sid = str(row.get("scenario_id", "")).strip()
        if not sid or sid in seen:
            continue
        seen.add(sid)
        dialogs.append(
            {
                "scenario_id": sid,
                "conversation": row.get("conversation", []),
            }
        )
        scenarios.append(
            {
                "id": sid,
                "emotion": row.get("emotion"),
                "appraisals": source_appraisals.get(sid, {}),
                "flagged": 0,
            }
        )

    by_dim: dict[str, list[dict]] = defaultdict(list)
    for row in appraisal_rows:
        dim = str(row.get("appraisal_dimension", "")).strip()
        if dim:
            by_dim[dim].append(row)

    write_jsonl(output_dir / "dialogs.jsonl", dialogs)
    write_jsonl(output_dir / "scenarios.jsonl", scenarios)
    for dim, rows in sorted(by_dim.items()):
        write_jsonl(output_dir / "task24_question" / f"{dim}.jsonl", rows)

    summary = {
        "split": split_name,
        "emotion_file": str(emotion_file),
        "appraisal_file": str(appraisal_file),
        "appraisal_source": str(appraisal_source),
        "dialogs": len(dialogs),
        "scenarios": len(scenarios),
        "dimensions": {k: len(v) for k, v in sorted(by_dim.items())},
    }
    (output_dir / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False), flush=True)


def ensure_vllm_ready(base_url: str, api_key: str, timeout_s: int) -> None:
    models_url = f"{base_url.rstrip('/')}/models"
    started = time.time()
    while True:
        probe = subprocess.run(
            [
                "curl",
                "-sf",
                models_url,
                "-H",
                f"Authorization: Bearer {api_key}",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        if probe.returncode == 0:
            return
        if (time.time() - started) >= timeout_s:
            raise SystemExit(
                f"vLLM not ready after {timeout_s}s at {models_url}."
            )
        time.sleep(5)


def start_vllm_if_needed(
    repo_root: Path,
    base_model: str,
    lora_path: str,
    lora_name: str,
    vllm_port: str,
    api_key: str,
    start_vllm: bool,
    ready_timeout_s: int,
) -> None:
    base_url = f"http://127.0.0.1:{vllm_port}/v1"
    if not start_vllm:
        print("START_VLLM=0, skip starting vLLM.", flush=True)
        return

    check = subprocess.run(
        [
            "curl",
            "-sf",
            f"{base_url}/models",
            "-H",
            f"Authorization: Bearer {api_key}",
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    if check.returncode == 0:
        print(f"Detected running vLLM on port {vllm_port}, reusing it.", flush=True)
        return

    logs_dir = repo_root / "run_tasks" / "logs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    log_file = logs_dir / f"run_evaluation_vllm_{vllm_port}.log"
    print(f"Starting vLLM on port {vllm_port} ...", flush=True)
    child_env = os.environ.copy()
    child_env["VLLM_MODEL"] = base_model
    child_env["VLLM_LORA_PATH"] = lora_path
    child_env["VLLM_LORA_NAME"] = lora_name
    child_env["VLLM_PORT"] = vllm_port
    child_env["QWEN_PORT"] = vllm_port

    with log_file.open("a", encoding="utf-8") as lf:
        subprocess.Popen(
            ["bash", "scripts/VLLM_lora_engine.sh"],
            cwd=repo_root,
            env=child_env,
            stdout=lf,
            stderr=lf,
            start_new_session=True,
        )

    ensure_vllm_ready(base_url=base_url, api_key=api_key, timeout_s=ready_timeout_s)
    print("vLLM is ready.", flush=True)


def run_one_task(
    *,
    repo_root: Path,
    task_name: str,
    fresh: bool,
    base_model: str,
    lora_path: str,
    lora_name: str,
    eval_model: str,
    vllm_port: str,
    api_key: str,
    task13_workers: str,
    task2_parallel: str,
    task4_parallel: str,
    task2_max_jobs: str,
    task4_max_jobs: str,
    prepared_typical_dir: Path,
    prepared_atypical_dir: Path,
    output_root_typical: Path,
    output_root_atypical: Path,
) -> None:
    base_url = f"http://127.0.0.1:{vllm_port}/v1"
    extra_args = ["--fresh"] if fresh else []

    def run_split(
        split_data_type: str,
        scenarios_file: Path,
        dialog_file: Path,
        question_dir: Path,
        output_root: Path,
    ) -> None:
        print(
            f"=== Running {task_name} on {split_data_type} holdout ===",
            flush=True,
        )
        child_env = os.environ.copy()
        child_env.update(
            {
                "QWEN_BASE_URL": base_url,
                "QWEN_API_KEY": api_key,
                "OPENAI_API_KEY": api_key,
                "QWEN_MODEL": base_model,
                "QWEN_LORA_PATH": lora_path,
                "QWEN_LORA_NAME": lora_name,
                "QWEN_EVAL_MODEL": eval_model,
                "QWEN_OUTPUT_LEAF": eval_model,
                "TASKS": task_name,
                "TASK13_WORKERS": task13_workers,
                "TASK2_PARALLEL": task2_parallel,
                "TASK4_PARALLEL": task4_parallel,
                "TASK2_MAX_JOBS": task2_max_jobs,
                "TASK4_MAX_JOBS": task4_max_jobs,
                "SCENARIOS_FILE": rel_path(scenarios_file, repo_root),
                "DIALOG_FILE": rel_path(dialog_file, repo_root),
                "QUESTION_DIR": rel_path(question_dir, repo_root),
                "OUTPUT_ROOT": rel_path(output_root, repo_root),
            }
        )
        cmd = [
            "bash",
            "run_tasks/run_all_eval.sh",
            "--data-type",
            split_data_type,
            "--model",
            "qwen",
            *extra_args,
        ]
        subprocess.run(cmd, cwd=repo_root, env=child_env, check=True)

    run_split(
        split_data_type="typical",
        scenarios_file=prepared_typical_dir / "scenarios.jsonl",
        dialog_file=prepared_typical_dir / "dialogs.jsonl",
        question_dir=prepared_typical_dir / "task24_question",
        output_root=output_root_typical,
    )
    run_split(
        split_data_type="atypical",
        scenarios_file=prepared_atypical_dir / "scenarios.jsonl",
        dialog_file=prepared_atypical_dir / "dialogs.jsonl",
        question_dir=prepared_atypical_dir / "task24_question",
        output_root=output_root_atypical,
    )


def main() -> int:
    repo_root = Path(env("REPO_ROOT", str(Path(__file__).resolve().parents[1]))).resolve()

    base_model = env("BASE_MODEL", str(repo_root / "models" / "Qwen3-8B"))
    lora_adapter_path = env("LORA_ADAPTER_PATH")
    model_name = env("MODEL_NAME", "qwen-lora")
    lora_name = env("LORA_NAME", model_name)
    # Keep MODEL_NAME for output naming; when no LoRA is attached, default eval model
    # should be the served base model to avoid 404 on custom aliases.
    eval_model_default = model_name if lora_adapter_path else base_model
    eval_model = env("EVAL_MODEL", eval_model_default)
    task = env("TASK", "all")
    tasks = env("TASKS", "task1 task2 task3 task4 task3_oracle task4_oracle")

    holdout_data_dir = Path(
        env(
            "HOLDOUT_DATA_DIR",
            str(repo_root / "appraisal_recovery_training" / "evaluation" / "holdout_data"),
        )
    )
    typical_emotion_file = Path(env("TYPICAL_EMOTION_FILE", str(holdout_data_dir / "typical_emotion_recognition.jsonl")))
    typical_appraisal_file = Path(env("TYPICAL_APPRAISAL_FILE", str(holdout_data_dir / "typical_appraisal_inference.jsonl")))
    atypical_emotion_file = Path(env("ATYPICAL_EMOTION_FILE", str(holdout_data_dir / "atypical_emotion_recognition.jsonl")))
    atypical_appraisal_file = Path(env("ATYPICAL_APPRAISAL_FILE", str(holdout_data_dir / "atypical_appraisal_inference.jsonl")))

    typical_appraisal_source = Path(
        env(
            "TYPICAL_APPRAISAL_SOURCE",
            str(
                repo_root
                / "appraisal_recovery_training"
                / "data"
                / "appraisal_recovery_typical_holdout_eval"
                / "scenarios.jsonl"
            ),
        )
    )
    atypical_appraisal_source = Path(
        env(
            "ATYPICAL_APPRAISAL_SOURCE",
            str(
                repo_root
                / "appraisal_recovery_training"
                / "data"
                / "appraisal_recovery_holdout_eval"
                / "scenarios.jsonl"
            ),
        )
    )
    prepared_typical_dir = Path(env("PREPARED_TYPICAL_DIR", str(holdout_data_dir / "prepared_typical")))
    prepared_atypical_dir = Path(env("PREPARED_ATYPICAL_DIR", str(holdout_data_dir / "prepared_atypical")))

    output_root_typical = Path(
        env(
            "OUTPUT_ROOT_TYPICAL",
            str(repo_root / "appraisal_recovery_training" / "evaluation" / "hold_out_typical"),
        )
    )
    output_root_atypical = Path(
        env(
            "OUTPUT_ROOT_ATYPICAL",
            str(repo_root / "appraisal_recovery_training" / "evaluation" / "holdout_atypical"),
        )
    )

    vllm_port = env("VLLM_PORT", "8200")
    qwen_api_key = env("QWEN_API_KEY", "EMPTY")
    start_vllm = env_bool("START_VLLM", True)
    fresh = env_bool("FRESH", False)
    vllm_ready_timeout = int(env("VLLM_READY_TIMEOUT", "240"))

    task13_workers = env("TASK13_WORKERS", "6")
    task2_parallel = env("TASK2_PARALLEL", "1")
    task4_parallel = env("TASK4_PARALLEL", "1")
    task2_max_jobs = env("TASK2_MAX_JOBS", "6")
    task4_max_jobs = env("TASK4_MAX_JOBS", "6")

    require_dir(repo_root / "run_tasks")
    require_dir(repo_root / "scripts")
    require_file(typical_emotion_file)
    require_file(typical_appraisal_file)
    require_file(atypical_emotion_file)
    require_file(atypical_appraisal_file)
    if not Path(base_model).is_dir():
        raise SystemExit(f"Missing base model: {base_model}")
    if lora_adapter_path and not Path(lora_adapter_path).is_dir():
        raise SystemExit(f"Missing LoRA adapter path: {lora_adapter_path}")

    output_root_typical.mkdir(parents=True, exist_ok=True)
    output_root_atypical.mkdir(parents=True, exist_ok=True)

    print(f"BASE_MODEL={base_model}", flush=True)
    print(f"LORA_ADAPTER_PATH={lora_adapter_path}", flush=True)
    print(f"LORA_NAME={lora_name}", flush=True)
    print(f"EVAL_MODEL={eval_model}", flush=True)
    print(f"TASK={task}", flush=True)
    print(f"TASKS={tasks}", flush=True)
    print(f"VLLM_PORT={vllm_port}", flush=True)
    print(
        "TASK13_WORKERS="
        f"{task13_workers} TASK2_MAX_JOBS={task2_max_jobs} TASK4_MAX_JOBS={task4_max_jobs}",
        flush=True,
    )
    print(f"OUTPUT_ROOT_TYPICAL={output_root_typical}", flush=True)
    print(f"OUTPUT_ROOT_ATYPICAL={output_root_atypical}", flush=True)

    prepare_split(
        split_name="typical",
        emotion_file=typical_emotion_file,
        appraisal_file=typical_appraisal_file,
        appraisal_source=typical_appraisal_source,
        output_dir=prepared_typical_dir,
    )
    prepare_split(
        split_name="atypical",
        emotion_file=atypical_emotion_file,
        appraisal_file=atypical_appraisal_file,
        appraisal_source=atypical_appraisal_source,
        output_dir=prepared_atypical_dir,
    )

    start_vllm_if_needed(
        repo_root=repo_root,
        base_model=base_model,
        lora_path=lora_adapter_path,
        lora_name=lora_name,
        vllm_port=vllm_port,
        api_key=qwen_api_key,
        start_vllm=start_vllm,
        ready_timeout_s=vllm_ready_timeout,
    )

    task_list = tasks.split() if task == "all" else [task]
    for task_name in task_list:
        run_one_task(
            repo_root=repo_root,
            task_name=task_name,
            fresh=fresh,
            base_model=base_model,
            lora_path=lora_adapter_path,
            lora_name=lora_name,
            eval_model=eval_model,
            vllm_port=vllm_port,
            api_key=qwen_api_key,
            task13_workers=task13_workers,
            task2_parallel=task2_parallel,
            task4_parallel=task4_parallel,
            task2_max_jobs=task2_max_jobs,
            task4_max_jobs=task4_max_jobs,
            prepared_typical_dir=prepared_typical_dir,
            prepared_atypical_dir=prepared_atypical_dir,
            output_root_typical=output_root_typical,
            output_root_atypical=output_root_atypical,
        )

    print("Done.", flush=True)
    print(f"Typical outputs: {output_root_typical}", flush=True)
    print(f"Atypical outputs: {output_root_atypical}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

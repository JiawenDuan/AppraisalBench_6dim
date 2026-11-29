# -*- coding: utf-8 -*-
"""
Run Experiencer–Responder dialog: load profile + corpus, pair them, build prompts,
run Conversation, save to jsonl. By default Experiencer speaks first; pass --responder_first
for atypical dialog where Responder opens with the seed event.

Usage: run from repo root. Start vLLM with scripts/run_engine_user.sh (port 8000)
and scripts/run_engine_assistant.sh (port 8001), then run scripts/run_dialog.sh.

CLI flags still use historical names (--user_model, --assistant_prompt, …); agents and
saved JSON turns use Experiencer / Responder keys.
"""
import argparse
import json
import csv
import random
import os
import sys
import time
from pathlib import Path

# Run from repo root; add interaction/ so that chatarena and utils resolve
_INTERACTION_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(_INTERACTION_DIR))

from chatarena.agent import Player
from chatarena.agent_assistant import Assistant
from chatarena.backends.openai_vllm import VLLMChat
from chatarena.environments.conversation import Conversation
from chatarena.arena import Arena
from utils.make_prompt import (
    build_user_and_assistant_descs,
    prompt_advanced_assistant,
    prompt_advanced_user,
    prompt_atypical_user,
    prompt_assistant,
)


# Agents speak under these names; JSONL "conversation" keys match after normalization below.
NAME_EXPERIENCER = "Experiencer"
NAME_RESPONDER = "Responder"

# Normalize legacy agent names if any message carries them.
_AGENT_NAME_TO_JSON_KEY = {
    NAME_EXPERIENCER: NAME_EXPERIENCER,
    NAME_RESPONDER: NAME_RESPONDER,
    "User": NAME_EXPERIENCER,
    "Assistant": NAME_RESPONDER,
}


def parse_args():
    parser = argparse.ArgumentParser(description="Run Experiencer–Responder dialog simulation.")
    parser.add_argument("--user_prompt", type=str, required=True,
                        help="Path to Experiencer prompt template (e.g. interaction/prompt/experiencer.txt).")
    parser.add_argument("--assistant_prompt", type=str, required=True,
                        help="Path to Responder prompt template (e.g. interaction/prompt/responder.txt).")
    parser.add_argument("--profile_file", type=str, default="",
                        help="Path to translated_user_profile.jsonl.")
    parser.add_argument("--corpus_file", type=str, default="",
                        help="Path to emotion_appraisal_corpus.tsv.")
    parser.add_argument("--scenario_file", type=str, default="",
                        help="Path to scenarios.jsonl used in advanced dialog mode.")
    parser.add_argument("--dialog_mode", type=str, default="base", choices=["base", "advanced"],
                        help="Prompt construction mode: base (profile+corpus) or advanced (scenario+appraisal_expansion).")
    parser.add_argument("--output_file", type=str, required=True,
                        help="Output path for dialogs (jsonl).")
    default_model_root = os.environ.get("MODEL_ROOT", str(root_dir() / "models"))
    parser.add_argument("--user_model", type=str, default=f"{default_model_root}/Qwen3-4B",
                        help="Model name/path for Experiencer (--user_* flags kept for backward compatibility).")
    parser.add_argument("--assistant_model", type=str, default=f"{default_model_root}/Qwen3-4B",
                        help="Model name/path for Responder (--assistant_* flags kept for backward compatibility).")
    parser.add_argument("--vllm_endpoint_user", type=str, default="http://localhost:8000/v1",
                        help="API base URL for Experiencer backend (vLLM or OpenAI-compatible endpoint).")
    parser.add_argument("--vllm_endpoint_assistant", type=str, default="http://localhost:8001/v1",
                        help="API base URL for Responder backend (vLLM or OpenAI-compatible endpoint).")
    parser.add_argument("--user_api_key", type=str, default="",
                        help="API key for Experiencer backend. If empty, use OPENAI_API_KEY; fallback to EMPTY.")
    parser.add_argument("--assistant_api_key", type=str, default="",
                        help="API key for Responder backend. If empty, use ASSISTANT_OPENAI_API_KEY or OPENAI_API_KEY; fallback to EMPTY.")
    parser.add_argument("--max_rounds", type=int, default=3,
                        help="Max dialog rounds (one round = Experiencer + Responder each one message).")
    parser.add_argument("--limit", type=int, default=None,
                        help="Max number of (profile, corpus) pairs to run (default: all).")
    parser.add_argument("--offset", type=int, default=0,
                        help="Start index for resuming generation (0-based).")
    parser.add_argument("--append", action="store_true",
                        help="Append to output_file instead of overwriting it.")
    parser.add_argument(
        "--skip_existing_in",
        type=str,
        default="",
        help=(
            "Advanced mode only: path to an existing dialog JSONL. Skip any scenario whose id "
            "already appears as scenario_id there. If this is the same file as --output_file, "
            "you must pass --append."
        ),
    )
    parser.add_argument("--random_seed", type=int, default=42,
                        help="Random seed for pairing.")
    parser.add_argument("--max_tokens", type=int, default=500,
                        help="Max tokens per response.")
    parser.add_argument("--temperature", type=float, default=0.7,
                        help="Sampling temperature.")
    parser.add_argument("--max_retries", type=int, default=2,
                        help="Retries per dialog sample on runtime/API failure.")
    parser.add_argument("--retry_sleep", type=float, default=2.0,
                        help="Seconds to sleep between retries.")
    parser.add_argument("--retry_on_content_filter", action="store_true",
                        help="If set, also retry when upstream returns content_filter errors.")
    parser.add_argument(
        "--responder_first",
        action="store_true",
        help="Responder speaks first (e.g. atypical dialog where Responder brings up the seed event).",
    )
    return parser.parse_args()


def load_profiles(path: Path) -> list[dict]:
    out = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            out.append(json.loads(line))
    return out


def load_corpus(path: Path) -> list[dict]:
    out = []
    with path.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            out.append(row)
    return out


def load_jsonl(path: Path) -> list[dict]:
    out = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            out.append(json.loads(line))
    return out


def load_scenario_ids_from_dialog_jsonl(path: Path) -> set[str]:
    """scenario_id values already present in an advanced-mode dialog JSONL."""
    ids: set[str] = set()
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            sid = row.get("scenario_id")
            if sid is not None and str(sid).strip():
                ids.add(str(sid).strip())
    return ids


def main(args):
    random.seed(args.random_seed)
    start_idx = max(0, args.offset)
    user_api_key = args.user_api_key or os.getenv("OPENAI_API_KEY", "EMPTY")
    assistant_api_key = (
        args.assistant_api_key
        or os.getenv("ASSISTANT_OPENAI_API_KEY")
        or os.getenv("OPENAI_API_KEY", "EMPTY")
    )

    # Paths relative to repo root (cwd when run via run_dialog.sh)
    root = Path.cwd()
    output_path = root / args.output_file
    user_prompt_path = root / args.user_prompt
    assistant_prompt_path = root / args.assistant_prompt

    skip_ids: set[str] = set()
    if args.skip_existing_in.strip() and args.dialog_mode != "advanced":
        raise SystemExit("--skip_existing_in is only supported with --dialog_mode advanced.")

    if args.dialog_mode == "advanced":
        scenario_path = root / args.scenario_file
        if not scenario_path.exists():
            raise FileNotFoundError(f"Scenario file not found: {scenario_path}")
        scenarios = load_jsonl(scenario_path)
        total_n = len(scenarios)
        if start_idx >= total_n:
            print(f"Offset out of range: offset={start_idx}, total={total_n}. Exit.")
            return
        end_idx = total_n if args.limit is None else min(total_n, start_idx + args.limit)
        n_pairs = end_idx - start_idx
        if n_pairs == 0:
            print("No scenario data. Exit.")
            return
        if args.skip_existing_in.strip():
            skip_path = root / args.skip_existing_in
            if not skip_path.is_file():
                raise FileNotFoundError(f"--skip_existing_in not found: {skip_path}")
            if skip_path.resolve() == output_path.resolve() and not args.append:
                raise SystemExit(
                    "When --skip_existing_in is the same file as --output_file, pass --append "
                    "so existing rows are not deleted before reading scenario_ids."
                )
            skip_ids = load_scenario_ids_from_dialog_jsonl(skip_path)
            print(
                f"[skip_existing] skip if id in {len(skip_ids)} scenario_id(s) from {skip_path}",
                flush=True,
            )
    else:
        profile_path = root / args.profile_file
        corpus_path = root / args.corpus_file
        if not profile_path.exists():
            raise FileNotFoundError(f"Profile file not found: {profile_path}")
        if not corpus_path.exists():
            raise FileNotFoundError(f"Corpus file not found: {corpus_path}")

        profiles = load_profiles(profile_path)
        corpus = load_corpus(corpus_path)
        total_n = len(corpus)
        if start_idx >= total_n:
            print(f"Offset out of range: offset={start_idx}, total={total_n}. Exit.")
            return
        end_idx = total_n if args.limit is None else min(total_n, start_idx + args.limit)
        # Event (corpus): use in order from top to bottom. Profile: random sample per dialog.
        n_pairs = end_idx - start_idx
        if n_pairs == 0 or len(profiles) == 0:
            print("No profile or corpus data. Exit.")
            return

        pairs = [(random.choice(profiles), corpus[i]) for i in range(start_idx, end_idx)]

    # One backend per agent (reused across dialogs)
    user_backend = VLLMChat(
        vllm_api_key=user_api_key,
        vllm_endpoint=args.vllm_endpoint_user,
        model_name_or_path=args.user_model,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        max_latest_messages=-1,
    )
    assistant_backend = VLLMChat(
        vllm_api_key=assistant_api_key,
        vllm_endpoint=args.vllm_endpoint_assistant,
        model_name_or_path=args.assistant_model,
        temperature=args.temperature,
        max_tokens=args.max_tokens,
        max_latest_messages=-1,
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    num_steps = args.max_rounds * 2  # Experiencer and Responder each speak per round

    write_mode = "a" if args.append else "w"
    wrote_count = 0
    with output_path.open(write_mode, encoding="utf-8") as fw:
        if args.dialog_mode == "advanced":
            items = scenarios[start_idx:end_idx]
        else:
            items = pairs

        for idx, item in enumerate(items, start=start_idx):
            if args.dialog_mode == "advanced":
                scenario_row = item
                sid = str(scenario_row.get("id", "")).strip()
                if sid and sid in skip_ids:
                    print(f"[skip-existing] scenario_id={sid}", flush=True)
                    continue
                print(
                    f"\n========== Dialog {idx + 1}/{total_n} (scenario_id={scenario_row.get('id', '')}, emotion={scenario_row.get('emotion', '')}) ==========",
                    flush=True,
                )
                user_prompt_name = Path(user_prompt_path).name
                if user_prompt_name == "atypical_experiencer.txt":
                    user_desc = prompt_atypical_user(scenario_row, template_path=user_prompt_path)
                else:
                    user_desc = prompt_advanced_user(scenario_row, template_path=user_prompt_path)
                assistant_desc = prompt_advanced_assistant(
                    scenario_row, template_path=assistant_prompt_path
                )
            else:
                profile_row, corpus_row = item
                print(
                    f"\n========== Dialog {idx + 1}/{total_n} (profile_id={profile_row.get('id', '')[:8]}..., corpus_id={corpus_row.get('Sentence_id', '')}) ==========",
                    flush=True,
                )
                user_desc, assistant_desc = build_user_and_assistant_descs(
                    profile_row,
                    corpus_row,
                    user_prompt_path=user_prompt_path,
                    assistant_prompt_path=assistant_prompt_path,
                )

            wrote_this_item = False
            for attempt in range(args.max_retries + 1):
                try:
                    user_agent = Player(name=NAME_EXPERIENCER, role_desc=user_desc, backend=user_backend)
                    assistant_agent = Assistant(
                        role_desc=assistant_desc, backend=assistant_backend, name=NAME_RESPONDER
                    )
                    player_names = (
                        [NAME_RESPONDER, NAME_EXPERIENCER]
                        if args.responder_first
                        else [NAME_EXPERIENCER, NAME_RESPONDER]
                    )
                    env = Conversation(player_names=player_names)
                    arena = Arena(players=[user_agent, assistant_agent], environment=env)
                    arena.launch_cli(
                        max_steps=num_steps,
                        interactive=False,
                        show_description=False,
                        show_message=True,
                    )

                    messages = env.message_pool.get_all_messages()
                    conv = [
                        {_AGENT_NAME_TO_JSON_KEY.get(m.agent_name, m.agent_name): m.content}
                        for m in messages
                    ]
                    if args.dialog_mode == "advanced":
                        record = {
                            "scenario_id": scenario_row.get("id", ""),
                            "emotion": scenario_row.get("emotion", ""),
                            "conversation": conv,
                        }
                    else:
                        record = {
                            "profile_id": profile_row.get("id", ""),
                            "corpus_id": corpus_row.get("Sentence_id", ""),
                            "conversation": conv,
                        }
                    fw.write(json.dumps(record, ensure_ascii=False) + "\n")
                    fw.flush()
                    wrote_count += 1
                    wrote_this_item = True
                    break
                except Exception as exc:
                    err_text = str(exc).lower()
                    is_content_filter = "content_filter" in err_text or "content management policy" in err_text
                    if is_content_filter and not args.retry_on_content_filter:
                        print(
                            f"[skip] idx={idx} attempt={attempt + 1}: content_filter hit, skip without retry",
                            flush=True,
                        )
                        break
                    if attempt < args.max_retries:
                        print(
                            f"[retry] idx={idx} attempt={attempt + 1}/{args.max_retries + 1}: {exc}",
                            flush=True,
                        )
                        time.sleep(max(0.0, args.retry_sleep))
                    else:
                        print(f"[skip] idx={idx}: failed after retries: {exc}", flush=True)

            if not wrote_this_item:
                continue
            if (idx + 1) % 10 == 0 or idx == start_idx:
                print(f"  {idx + 1}/{total_n}", flush=True)

    print(f"Done. Wrote {wrote_count} dialogs to {output_path}", flush=True)


if __name__ == "__main__":
    args = parse_args()
    main(args)

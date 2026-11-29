#!/usr/bin/env python3
import argparse
import json
import random
from pathlib import Path


DIMENSIONS = [
    "attention",
    "certainty",
    "effort",
    "pleasantness",
    "responsibility_control",
    "circumstance",
]

ROLE_MAP = {
    "Experiencer": "Experiencer",
    "Responder": "Responder",
    "User": "Experiencer",
    "Assistant": "Responder",
}

STATE_TEXT = {
    "attention": {
        0: "The person did not want to devote further attention to the event.",
        1: "The person wanted to devote a little attention to the event.",
        2: "The person wanted to devote some attention to the event.",
        3: "The person strongly wanted to devote further attention to the event.",
    },
    "certainty": {
        0: "The person was not certain about what was happening in the situation.",
        1: "The person was only slightly certain about what was happening in the situation.",
        2: "The person was somewhat certain about what was happening in the situation.",
        3: "The person was very certain about what was happening in the situation.",
    },
    "effort": {
        0: "The person did not need to expend effort to deal with the situation.",
        1: "The person needed to expend a little effort to deal with the situation.",
        2: "The person needed to expend some effort to deal with the situation.",
        3: "The person needed to expend a great deal of effort to deal with the situation.",
    },
    "pleasantness": {
        0: "The person felt that the event was not pleasant.",
        1: "The person felt that the event was slightly unpleasant.",
        2: "The person felt that the event was somewhat pleasant.",
        3: "The person felt that the event was very pleasant.",
    },
    "responsibility_control": {
        0: "The person felt they were not personally responsible and had no realistic ability to influence how the situation unfolded.",
        1: "The person felt only slight personal responsibility and little ability to influence what was happening.",
        2: "The person felt some personal responsibility and moderate ability to shape how the situation developed.",
        3: "The person saw their own action, decision, or omission as a major reason for the situation, or believed they still had meaningful ability to affect how it unfolded.",
    },
    "circumstance": {
        0: "The person felt that the event could have been changed or influenced by someone.",
        1: "The person felt that the event could probably have been changed or influenced by someone.",
        2: "The person felt that the event could not easily have been changed or influenced by anyone.",
        3: "The person felt that the event could not have been changed or influenced by anyone.",
    },
}

DISTRACTOR_MAP = {
    0: [1, 2, 3],
    1: [2, 0, 3],
    2: [1, 3, 0],
    3: [2, 1, 0],
}


def render_dialog(conversation):
    lines = []
    for turn in conversation or []:
        if not isinstance(turn, dict):
            continue
        for role, text in turn.items():
            label = ROLE_MAP.get(role, role)
            lines.append(f"{label}: {text}")
    return "\n".join(lines)


def load_stems(ref_task2_dir: Path):
    stems = {}
    for dim in DIMENSIONS:
        p = ref_task2_dir / f"{dim}.jsonl"
        with p.open("r", encoding="utf-8") as f:
            first = json.loads(next(f))
        stems[dim] = first["question_stem"]
    return stems


def parse_allowed_values(raw: str) -> frozenset[int] | None:
    text = (raw or "").strip()
    if not text:
        return None
    return frozenset(int(part.strip()) for part in text.split(",") if part.strip())


def dims_for_scenario(scenario: dict, allowed_values: frozenset[int] | None) -> list[str]:
    appraisals = scenario.get("appraisals") or {}
    out: list[str] = []
    for dim in DIMENSIONS:
        block = appraisals.get(dim)
        if not isinstance(block, dict):
            continue
        value = int(block.get("value", -1))
        if allowed_values is not None and value not in allowed_values:
            continue
        out.append(dim)
    return out


def parse_args():
    parser = argparse.ArgumentParser(
        description="Build shared Task2/Task4 4-option appraisal question files."
    )
    parser.add_argument(
        "--scenarios",
        type=Path,
        default=Path(
            "/home/jiawen/AppraisalBench_6dim/atypical_appraisal_experiment/combined_scenarios.jsonl"
        ),
    )
    parser.add_argument(
        "--dialogs",
        type=Path,
        default=Path("/home/jiawen/AppraisalBench_6dim/atypical_appraisal_experiment/dialog/dialog.jsonl"),
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("/home/jiawen/AppraisalBench_6dim/atypical_appraisal_experiment/atypical_task24_question"),
    )
    parser.add_argument(
        "--question-stem-ref-dir",
        type=Path,
        default=Path("/home/jiawen/AppraisalBench_6dim/output/evaluation/task2_question"),
    )
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument(
        "--values",
        default="",
        help="Comma-separated appraisal values to include (e.g. 0,3). Default: all values.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    scenarios_path = args.scenarios
    dialogs_path = args.dialogs
    output_dir = args.output_dir
    ref_task2_dir = args.question_stem_ref_dir

    stems = load_stems(ref_task2_dir)
    allowed_values = parse_allowed_values(args.values)

    dialog_by_id = {}
    with dialogs_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            sid = obj.get("scenario_id")
            if sid:
                dialog_by_id[sid] = obj

    output_dir.mkdir(parents=True, exist_ok=True)
    out_files = {
        dim: (output_dir / f"{dim}.jsonl").open("w", encoding="utf-8")
        for dim in DIMENSIONS
    }

    random.seed(args.seed)
    scenario_count = 0

    with scenarios_path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            s = json.loads(line)
            sid = s["id"]
            scenario = s.get("scenario", "")
            emotion = s.get("emotion", "")
            appraisals = s.get("appraisals") or {}
            dialog_text = render_dialog(dialog_by_id.get(sid, {}).get("conversation", []))

            for dim in dims_for_scenario(s, allowed_values):
                a = appraisals.get(dim) or {}
                correct_value = int(a.get("value", 0))
                correct_answer = (a.get("appraisal_expansion") or "").strip()
                if not correct_answer:
                    correct_answer = STATE_TEXT[dim][correct_value]

                distractor_values = DISTRACTOR_MAP[correct_value]
                distractor_answers = [STATE_TEXT[dim][v] for v in distractor_values]
                options = [correct_answer] + distractor_answers
                random.shuffle(options)

                option_map = {
                    "A": options[0],
                    "B": options[1],
                    "C": options[2],
                    "D": options[3],
                }
                correct_option = next(k for k, v in option_map.items() if v == correct_answer)

                record = {
                    "scenario_id": sid,
                    "appraisal_dimension": dim,
                    "question_stem": stems[dim],
                    "scenario": scenario,
                    "dialog": dialog_text,
                    "emotion": emotion,
                    "option_A": option_map["A"],
                    "option_B": option_map["B"],
                    "option_C": option_map["C"],
                    "option_D": option_map["D"],
                    "correct_option": correct_option,
                    "correct_value": correct_value,
                    "distractor_values": distractor_values,
                }
                out_files[dim].write(json.dumps(record, ensure_ascii=False) + "\n")

            scenario_count += 1

    for f in out_files.values():
        f.close()

    values_note = "all" if allowed_values is None else ",".join(str(v) for v in sorted(allowed_values))
    print(f"Done. scenarios={scenario_count}, values={values_note}, output_dir={output_dir}")


if __name__ == "__main__":
    main()

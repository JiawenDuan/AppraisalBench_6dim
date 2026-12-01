# Base dialogue label audit

We matched dialogue IDs and gold emotions to the GPT-4o Base evaluation outputs underlying Tables 2 and 3. For the congruent condition we intersected prediction IDs with the unflagged scenario IDs. We scanned all utterances from both speakers using case-insensitive whole-word matching. We excluded prompts, answer options, and metadata. Each dialogue counts once per row. The complete dictionary is in audit.py.

| Dialogue-level match | Congruent (771) | Incongruent (275) |
|---|---:|---:|
| Any literal emotion category name (including joy and happiness) | 19 | 1 |
| Any emotion in the expanded dictionary | 53 | 4 |
| Gold emotion in the expanded dictionary | 39 | 1 |
| Any listed appraisal-dimension term | 153 | 30 |

The expanded dictionary includes common forms such as angry and selected direct synonyms such as afraid and scared. Word matches can describe objects, other people or social formulas. In the sole incongruent gold match (sample_0721__to_fear), scared and afraid describe the experiencer’s daughter. Congruent dialogues include direct target disclosures such as “I was scared that it would be something life-threatening.” The 208 dimension-term matches were inspected in context windows. They include everyday uses such as paying attention and losing control. No explicit annotation-style dimension/value assignment was observed among those matches. This dictionary does not test all possible paraphrases.

| GPT-4o Base accuracy | Congruent | Incongruent |
|---|---:|---:|
| All dialogues | 639/771 (82.88%) | 133/275 (48.36%) |
| Excluding all dialogues with any expanded emotion match | 591/718 (82.31%) | 132/271 (48.71%) |

This sensitivity check reuses stored predictions. The subset filter is broader than direct gold-label disclosure. It does not remove appraisal terms or all possible semantic cues.

From the repository root, run the following command using the archived output directory containing dialog/gpt4o/dialog.jsonl and evaluation/task1/gpt-4o.jsonl.

```sh
python3 'ARR Oct rebuttal/leakage-audit/audit.py' '/Users/duanjiawen/Desktop/NLP projects/appraisal_based_reasoning/dataset/output'
```

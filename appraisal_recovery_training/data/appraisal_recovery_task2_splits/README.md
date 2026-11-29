# Appraisal Recovery Task2 Splits

This directory contains the incongruent appraisal-level split for Appraisal Recovery Training.

- Source questions: `atypical/evaluation/task24_question`
- Source teacher evaluations: `atypical/evaluation/task2`
- Sample unit: `(scenario_id, appraisal_dimension)`
- Stratification: `appraisal_dimension, emotion, correct_value`
- Split seed: `42`
- Teacher rule for SFT training data: `teacher_correct_count >= 5 out of 8`

## Files

- `all_unfiltered.jsonl`: all 1364 appraisal-level Task2 items with teacher vote metadata.
- `train_candidates_unfiltered.jsonl`: unfiltered train side of the 80/20 split (1091 items).
- `train_teacher_majority_5of8.jsonl`: SFT training candidates after applying the 5/8 teacher-majority rule within train (529 items).
- `test_unfiltered.jsonl`: held-out test side of the split, intentionally unfiltered by teacher success (273 items).
- `split_summary.json`: counts, distributions, teacher list, and file metadata.

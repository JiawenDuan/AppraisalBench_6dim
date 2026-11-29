# Typical Appraisal Recovery Task2 Splits

This directory contains the typical appraisal-level split for Appraisal Recovery Training.

- Source questions: `output/evaluation/task2_question`
- Source teacher evaluations: `output/evaluation/task2`
- Sample unit: `(scenario_id, appraisal_dimension)`
- Stratification: `appraisal_dimension, emotion, correct_value`
- Split seed: `42`
- Teacher rule for SFT training data: `teacher_correct_count >= 5 out of 8`

## Files

- `all_unfiltered.jsonl`: all 4626 appraisal-level Task2 items with teacher vote metadata.
- `train_candidates_unfiltered.jsonl`: unfiltered train side of the 80/20 split (3697 items).
- `train_teacher_majority_5of8.jsonl`: SFT training candidates after applying the 5/8 teacher-majority rule within train (1621 items).
- `test_unfiltered.jsonl`: held-out test side of the split, intentionally unfiltered by teacher success (929 items).
- `split_summary.json`: counts, distributions, teacher list, and file metadata.

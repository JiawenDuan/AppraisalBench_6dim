# GPT-4o Task1 Cue Error Analysis by gpt-4o-mini

- judge model: gpt-4o-mini
- standard: same conservative three-way cue coverage standard used for previous gpt-4o-mini analysis
- total task1 rows: 400
- wrong rows total: 212
- wrong rows judged: 211
- api/content-filter error rows excluded from cue judgment: 1
- excluded error sample_ids: sample_0065__to_sadness

## Overall

- clear_cue_model_missed: 146 (69.2%)
- partial_or_ambiguous_cue: 52 (24.6%)
- weak_or_missing_cue: 13 (6.2%)
- cue_weak_missing_or_partial_combined: 65 (30.8%)

## By Target Emotion

- anger: clear_cue_model_missed=34, partial_or_ambiguous_cue=6, weak_or_missing_cue=1 (n=41)
- disgust: clear_cue_model_missed=12, partial_or_ambiguous_cue=8, weak_or_missing_cue=5 (n=25)
- fear: clear_cue_model_missed=16, partial_or_ambiguous_cue=12, weak_or_missing_cue=0 (n=28)
- guilt: clear_cue_model_missed=2, partial_or_ambiguous_cue=0, weak_or_missing_cue=0 (n=2)
- sadness: clear_cue_model_missed=71, partial_or_ambiguous_cue=25, weak_or_missing_cue=7 (n=103)
- shame: clear_cue_model_missed=11, partial_or_ambiguous_cue=1, weak_or_missing_cue=0 (n=12)

## By Converted Dimension Presence

- attention: clear_cue_model_missed=12, partial_or_ambiguous_cue=8, weak_or_missing_cue=5 (dimension occurrences=25)
- certainty: clear_cue_model_missed=34, partial_or_ambiguous_cue=17, weak_or_missing_cue=0 (dimension occurrences=51)
- circumstance: clear_cue_model_missed=132, partial_or_ambiguous_cue=44, weak_or_missing_cue=8 (dimension occurrences=184)
- effort: clear_cue_model_missed=30, partial_or_ambiguous_cue=15, weak_or_missing_cue=4 (dimension occurrences=49)
- pleasantness: clear_cue_model_missed=12, partial_or_ambiguous_cue=8, weak_or_missing_cue=5 (dimension occurrences=25)
- responsibility_control: clear_cue_model_missed=70, partial_or_ambiguous_cue=12, weak_or_missing_cue=4 (dimension occurrences=86)

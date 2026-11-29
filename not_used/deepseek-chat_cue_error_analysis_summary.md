# DeepSeek Task1 Cue Error Analysis

- total task1 rows: 400
- wrong task1 rows analyzed: 216

## Overall

- clear_cue_model_missed: 151 (69.9%)
- partial_or_ambiguous_cue: 57 (26.4%)
- weak_or_missing_cue: 8 (3.7%)

## By Target Emotion

- anger: partial_or_ambiguous_cue=9, clear_cue_model_missed=28, weak_or_missing_cue=1 (n=38)
- disgust: clear_cue_model_missed=34, weak_or_missing_cue=7, partial_or_ambiguous_cue=7 (n=48)
- fear: clear_cue_model_missed=16, partial_or_ambiguous_cue=11 (n=27)
- guilt: clear_cue_model_missed=4 (n=4)
- sadness: partial_or_ambiguous_cue=30, clear_cue_model_missed=57 (n=87)
- shame: clear_cue_model_missed=12 (n=12)

## By Converted Dimension Presence

- attention: clear_cue_model_missed=34, weak_or_missing_cue=7, partial_or_ambiguous_cue=7 (dimension occurrences=48)
- certainty: partial_or_ambiguous_cue=14, clear_cue_model_missed=35 (dimension occurrences=49)
- circumstance: partial_or_ambiguous_cue=50, clear_cue_model_missed=113, weak_or_missing_cue=1 (dimension occurrences=164)
- effort: partial_or_ambiguous_cue=17, clear_cue_model_missed=19, weak_or_missing_cue=1 (dimension occurrences=37)
- pleasantness: clear_cue_model_missed=34, weak_or_missing_cue=7, partial_or_ambiguous_cue=7 (dimension occurrences=48)
- responsibility_control: clear_cue_model_missed=63, partial_or_ambiguous_cue=19 (dimension occurrences=82)

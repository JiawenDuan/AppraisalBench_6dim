> **Q1. Does the Base emotion-recognition prompt encourage models to select the event-default emotion?**

**A1.** We thank the reviewer for flagging this ambiguity. We intended the sentence to distinguish the experiencer’s reaction at the time of the event from a later change in mood. We understand the concern that asking models to prioritize the emotion that “fits the event itself” could lead them to discount the experiencer’s interpretation.

To test this directly, we evaluated seven models on the same 100 randomly sampled incongruent cases using two versions of the Base prompt that differed only in whether they included this sentence. For each model, we report the percentage of the 100 cases in which it selected the event-default emotion.

| Model | Original prompt (%) | Sentence removed (%) | Change (pp) |
|---|---:|---:|---:|
| Qwen-Plus | 22 | 25 | +3 |
| Qwen3-Max | 25 | 24 | −1 |
| GPT-4o | 25 | 26 | +1 |
| Kimi-K2.5 | 26 | 24 | −2 |
| DeepSeek-V4-Flash | 23 | 28 | +5 |
| DeepSeek-V4-Pro | 23 | 29 | +6 |
| MiniMax-M2.5 | 20 | 22 | +2 |
| **Mean** | **23.4** | **25.4** | **+2.0** |

Removing the sentence reduced event-default predictions for two models and increased them for five. Across the seven models, the mean rate rose from 23.4% to 25.4%. Thus, on these incongruent cases, event-default predictions persisted without the flagged instruction. We will include both prompt versions and the per-model results in Appendix B.2.

> **Q2. Numerical and metric discrepancies in evaluation tables**

**A2.** In Table 2, GPT-4o’s seven per-class F1 scores average to **78.91%** (macro-F1), while **82.88%** is its overall accuracy (639/771 correct). Class counts in table order are 140, 122, 117, 126, 97, 70, and 99. We will clarify both metrics in Section 5 and Table 2. We sincerely thank the reviewer for carefully reviewing our content.

In **Tables 4 and 5**, each option expresses one of four enISEAR appraisal levels in the context of the dialogue. Unstarred scores require the exact level (25% chance). Starred scores assess direction: a prediction in the same lower or upper pair as the gold level counts as correct (50% chance). On reflection, we think this experiment is less directly related to the main question of our study, so we will omit the starred metric from the revised paper.

> **Q3. Gaps in reproducibility and pipeline verification**

**A3.** We used GPT-4o (`gpt-4o`) for both scenario expansion and dialogue generation. Scenario generation used the API defaults for temperature and output length. For dialogue generation, we set the temperature to 0.7 and the output limit to 500 tokens per turn.

For each appraisal-recovery item, we generated four interpretations of the same event, one for each level of the target appraisal dimension. The three alternative levels supplied the distractors, and we shuffled the four options before evaluation.

The dialogue prompts instructed the model to avoid explicit labels. We will use case-insensitive whole-word matching to scan the final Base dialogues. For each condition, we will report the number and percentage of dialogues containing (i) any listed emotion term, (ii) a term for the gold emotion, and (iii) any listed appraisal term.

> **Q5. Editorial and visual discrepancies in the appendix**

**A5.** We apologize for these oversights and thank the reviewer for catching them. Figure 10 shows Layer 14, as stated in its caption. We will correct the corresponding reference in Appendix D, remove the duplicate heading, and fix the broken cross-reference.

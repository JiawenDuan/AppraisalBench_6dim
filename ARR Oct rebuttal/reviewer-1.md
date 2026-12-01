We thank the reviewer for identifying a potential source of bias in the emotion-recognition prompt and for checking how the scores in Table 2 were aggregated.

> **Q1. Does the Base prompt encourage models to select the event-default emotion?**

**A1.** We intended the sentence “prioritize the emotion that fits the event itself” to distinguish the experiencer’s response at the time of the event from a later shift in mood. We understand the reviewer’s concern that this wording could lead models to discount the experiencer’s interpretation. To test its effect, we evaluated seven models on the same 100 randomly sampled incongruent cases using the original Base prompt and a version with only that sentence removed. For each model, we report the percentage of all 100 cases in which it selected the event-default emotion.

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

Removing the sentence increased the event-default prediction rate for five models and decreased it for two. The mean rose from 23.4% to 25.4%. On this sample, models continued to select the event-default emotion after the sentence was removed, and we observed no consistent reduction across models. We will include both prompt versions and the per-model results in the appendix.

> **Q2. Why does Table 2 report 82.88% for GPT-4o Base when the seven emotion scores average to 78.91%?**

**A2.** The reviewer’s calculation is correct. The seven emotion columns report **per-class F1**, and their arithmetic mean is **78.91% (macro-F1)**. The final column reports **overall accuracy**. We verified from the individual predictions that GPT-4o correctly classified **639 of 771** congruent instances, yielding **82.88%**. The gold-label counts, in table order, are Happiness 140, Sadness 122, Anger 117, Fear 126, Disgust 97, Shame 70, and Guilt 99.

The macro-averaging description in Section 5 and the “Avg.” column header made it reasonable to read the final column as the mean of the preceding seven. We will correct the emotion-recognition metric description in Section 5, identify the seven category scores as per-class F1 in the Table 2 caption, rename the final column “Overall accuracy,” and provide the per-class counts in the appendix.

We also thank the reviewer for flagging the editorial issues. We will correct the wording in Appendix B.2, remove the duplicate “Attention Analysis” heading, and fix the unresolved section reference.
We are sincerely thankful for the reviewer taking time to read our paper again
Thank you for reviewing our revision and for pointing out where your earlier questions remain unanswered.

> **Q1. What do the Augmented and Oracle prompts actually provide?**

**A1.** Thank you for raising this again. Appendix B.2 gives the Base prompts for both tasks.

**Emotion Recognition.** Augmented appends six labeled, natural-language descriptions to the dialogue. Each describes how the experiencer appraised this event along one dimension: attention, certainty, effort, pleasantness, responsibility–control, or circumstance. Oracle retains these descriptions and adds definitions of all six dimensions and a theory-based appraisal profile for each of the seven candidate emotions. The prompt asks the model to compare the experiencer’s appraisals with these typical patterns when choosing an emotion label.

**Appraisal Recovery.** Augmented adds a sentence giving the experiencer’s gold emotion label alongside the dialogue, the question about one appraisal dimension, and the four answer options. Oracle further supplies a definition of the queried dimension and the typical appraisal profile of the **given emotion**. The model uses that profile as guidance when selecting the option that best describes the experiencer’s appraisal in this dialogue.

We will include the full Augmented and Oracle templates for both tasks in Appendix B.2.

> **Q2. Errors in the references**

**A2.** Thank you for flagging these errors. We checked the bibliography against the original sources and will correct the author details in Gandhi et al. and the author list, title, and pages in Sabour et al.

> **Q3. What does “SFT gain over backbone” measure, and how do the two training conditions differ?**

**A3.** “Backbone” means Llama-3.1-8B-Instruct before our fine-tuning. In appraisal-oriented CoT SFT, the training response explains the experiencer’s appraisal before giving the answer. In direct-answer SFT, the target response gives only the answer. The figure plots appraisal-oriented CoT SFT accuracy minus backbone accuracy. On incongruent emotion recognition, **+6.6 percentage points** is the gain over that starting model.

Section 7 also reports a second comparison on the same incongruent test items. CoT SFT scored **54.10%** and direct-answer SFT **51.37%** on emotion recognition (+2.73 points). On appraisal recovery, the scores were **44.69%** and **39.93%** (+4.76 points). We will label the plotted comparison explicitly and present the three models’ absolute scores together so readers can see both comparisons directly.

> **Q4. Figure 1 and appendix proofreading**

**A4.** Thank you for raising this question about the example in Figure 1. Another driver hit the family’s parked car and drove away. The hit-and-run would typically prompt anger at the driver. In the incongruent dialogue, however, the experiencer recalls noticing that the car was sticking out and leaving it where it was. They blame themselves for failing to move it and feel guilty. We will clarify the event and the reason for the experiencer’s self-blame in the figure, and correct the speaker labels to R–E–R–E. We also apologize for overlooking the duplicate appendix heading and will remove it.

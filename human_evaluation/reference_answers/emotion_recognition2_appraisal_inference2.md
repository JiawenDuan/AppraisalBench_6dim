# Reference Answers: emotion_recognition2 + appraisal_inference2

Source JSON: `/home/jiawen/AppraisalBench_6dim/human_evaluation/reference_answers/emotion_recognition2_appraisal_inference2_reference_answers.json`
Record count: 7

## Overview

1. `sample_0699` | emotion gold: **Anger** | appraisal questions: 5 | dimensions: attention, effort, pleasantness, responsibility_control, circumstance
2. `sample_0038` | emotion gold: **Disgust** | appraisal questions: 2 | dimensions: pleasantness, responsibility_control
3. `sample_0338` | emotion gold: **Fear** | appraisal questions: 4 | dimensions: certainty, effort, pleasantness, responsibility_control
4. `sample_0133` | emotion gold: **Guilt** | appraisal questions: 3 | dimensions: pleasantness, responsibility_control, circumstance
5. `sample_0733` | emotion gold: **Joy** | appraisal questions: 6 | dimensions: attention, certainty, effort, pleasantness, responsibility_control, circumstance
6. `sample_0401` | emotion gold: **Sadness** | appraisal questions: 5 | dimensions: attention, effort, pleasantness, responsibility_control, circumstance
7. `sample_0934` | emotion gold: **Shame** | appraisal questions: 2 | dimensions: certainty, pleasantness

---

## 1. `sample_0699`

### Emotion Recognition

Question ID: `sample_0699__emo_baseline_task1_base`

Gold emotion: **Anger**

<details>
<summary>Dialog / prompt</summary>

```text
You are given a dialog between a experiencer and a responder about an emotionally significant event.

The dialog:

Experiencer: I don’t even know what to believe anymore—every memory feels like it’s been tampered with, and I can’t shake the feeling that there’s so much more I don’t know.
Responder: That sounds really unsettling, like you’re questioning everything you thought was solid. What’s standing out the most for you right now?
Experiencer: It’s the way she shaped things, like she was deliberately steering how I saw my sister—every word, every detail feels like it was calculated, and I can’t stop wondering what her motives were.
Responder: That’s a lot to carry, especially feeling like her words were so intentional. What do you think her motives might have been?
Experiencer: I keep circling back to the idea that she wanted control, like she needed to dictate how we saw each other—maybe to keep things divided, or to make sure she stayed at the center of everything.
Responder: It sounds like you’re seeing a pattern in how she tried to influence things, almost like it was all about keeping herself in control. How does that realization sit with you?
```

</details>

Options: Anger, Disgust, Fear, Guilt, Joy, Sadness, Shame, Not Clear

### Appraisal Inference

Question ID: `scenario_003__sample_0699__appraisal_inference_base`

Scenario order: `3`

Scenario emotion: **anger**

<details>
<summary>Conversation shown to annotator</summary>

```text
Experiencer: I don’t even know what to believe anymore—every memory feels like it’s been tampered with, and I can’t shake the feeling that there’s so much more I don’t know.
Responder: That sounds really unsettling, like you’re questioning everything you thought was solid. What’s standing out the most for you right now?
Experiencer: It’s the way she shaped things, like she was deliberately steering how I saw my sister—every word, every detail feels like it was calculated, and I can’t stop wondering what her motives were.
Responder: That’s a lot to carry, especially feeling like her words were so intentional. What do you think her motives might have been?
Experiencer: I keep circling back to the idea that she wanted control, like she needed to dictate how we saw each other—maybe to keep things divided, or to make sure she stayed at the center of everything.
Responder: It sounds like you’re seeing a pattern in how she tried to influence things, almost like it was all about keeping herself in control. How does that realization sit with you?
```

</details>

#### Q1: `attention`

```text
Scenario 003, Question 1 of 5 for this scenario.

Question: Which interpretation best reflects how much further **attention** the Experiencer wants to give to what happened?

A. The person briefly considered the situation but chose not to dwell on the unclear details or revisit past conversations extensively.
B. The person reviewed old messages and reflected on past interactions to better understand the situation, but the person did not feel compelled to analyze every detail exhaustively.
C. The person felt drained by the situation and wished to stop revisiting the details of the person's mother’s actions and past conversations.
D. The person felt compelled to keep returning to the situation, as though lingering on the details might help the person piece together the truth.
E. Not clear
```

Correct answer: **D. The person felt compelled to keep returning to the situation, as though lingering on the details might help the person piece together the truth.**

Options:

- **A.** The person briefly considered the situation but chose not to dwell on the unclear details or revisit past conversations extensively.
- **B.** The person reviewed old messages and reflected on past interactions to better understand the situation, but the person did not feel compelled to analyze every detail exhaustively.
- **C.** The person felt drained by the situation and wished to stop revisiting the details of the person's mother’s actions and past conversations.
- **D.** The person felt compelled to keep returning to the situation, as though lingering on the details might help the person piece together the truth. **[CORRECT]**
- **E.** Not clear

#### Q2: `effort`

```text
Scenario 003, Question 2 of 5 for this scenario.

Question: Which interpretation best reflects how much **mental or physical **effort**** the Experiencer feels is needed to deal with the situation?

A. The person saw the situation as requiring minimal effort, as the person simply reviewed past messages and reflected on prior conversations without needing extensive investigation.
B. The person saw the situation as requiring some effort, as the person revisited past conversations and reviewed old messages to make sense of the inconsistencies.
C. The person saw the situation as requiring little effort, as the person passively reflected on past events without taking immediate action.
D. The person found oneself mentally exhausted, feeling that the search for clarity demanded relentless concentration and emotional energy to untangle the lies.
E. Not clear
```

Correct answer: **D. The person found oneself mentally exhausted, feeling that the search for clarity demanded relentless concentration and emotional energy to untangle the lies.**

Options:

- **A.** The person saw the situation as requiring minimal effort, as the person simply reviewed past messages and reflected on prior conversations without needing extensive investigation.
- **B.** The person saw the situation as requiring some effort, as the person revisited past conversations and reviewed old messages to make sense of the inconsistencies.
- **C.** The person saw the situation as requiring little effort, as the person passively reflected on past events without taking immediate action.
- **D.** The person found oneself mentally exhausted, feeling that the search for clarity demanded relentless concentration and emotional energy to untangle the lies. **[CORRECT]**
- **E.** Not clear

#### Q3: `pleasantness`

```text
Scenario 003, Question 3 of 5 for this scenario.

Question: Which interpretation best reflects how **pleasant or unpleasant** the Experiencer finds the situation?

A. The person appraised the event as somewhat pleasant because uncovering the truth, despite its complexities, offered a sense of clarity and empowerment.
B. The person appraised the event as slightly pleasant because uncovering some truths, though unsettling, provided a small sense of clarity.
C. The person appraised the discovery as a positive turning point, appreciating the opportunity to uncover hidden truths and gain clarity about the person's family dynamics.
D. The person evaluated the situation as deeply unsettling, with no redeeming aspect to soften the underlying betrayal the person experienced.
E. Not clear
```

Correct answer: **D. The person evaluated the situation as deeply unsettling, with no redeeming aspect to soften the underlying betrayal the person experienced.**

Options:

- **A.** The person appraised the event as somewhat pleasant because uncovering the truth, despite its complexities, offered a sense of clarity and empowerment.
- **B.** The person appraised the event as slightly pleasant because uncovering some truths, though unsettling, provided a small sense of clarity.
- **C.** The person appraised the discovery as a positive turning point, appreciating the opportunity to uncover hidden truths and gain clarity about the person's family dynamics.
- **D.** The person evaluated the situation as deeply unsettling, with no redeeming aspect to soften the underlying betrayal the person experienced. **[CORRECT]**
- **E.** Not clear

#### Q4: `responsibility_control`

```text
Scenario 003, Question 4 of 5 for this scenario.

Question: Which interpretation best reflects the Experiencer's sense of **personal responsibility** and **control** over how the situation unfolded?

A. The person saw oneself as partially responsible for trusting the person's mother’s accounts but believed the person had some capacity to uncover the truth by revisiting past conversations and evidence.
B. The person saw oneself as having minimal involvement in creating the situation and felt powerless to alter the dynamics shaped by the person's mother’s control over communication.
C. The person believed the person had played a significant role in allowing the person's mother to control the narrative and felt confident the person could now uncover the full truth by continuing the person's investigation.
D. The person saw the situation as entirely outside the person's control or influence, feeling that the person's mother’s actions had dictated how events unfolded.
E. Not clear
```

Correct answer: **D. The person saw the situation as entirely outside the person's control or influence, feeling that the person's mother’s actions had dictated how events unfolded.**

Options:

- **A.** The person saw oneself as partially responsible for trusting the person's mother’s accounts but believed the person had some capacity to uncover the truth by revisiting past conversations and evidence.
- **B.** The person saw oneself as having minimal involvement in creating the situation and felt powerless to alter the dynamics shaped by the person's mother’s control over communication.
- **C.** The person believed the person had played a significant role in allowing the person's mother to control the narrative and felt confident the person could now uncover the full truth by continuing the person's investigation.
- **D.** The person saw the situation as entirely outside the person's control or influence, feeling that the person's mother’s actions had dictated how events unfolded. **[CORRECT]**
- **E.** Not clear

#### Q5: `circumstance`

```text
Scenario 003, Question 5 of 5 for this scenario.

Question: From the Experiencer's perspective, which interpretation best reflects whether the situation could have been **changed or influenced by anyone**?

A. The person interpreted the person's mother’s long-term control over communication as a circumstance that could not easily have been altered by anyone involved.
B. The person interpreted the event as influenced by the person's mother’s deliberate choices to control communication and shape narratives within the family.
C. The person interpreted the person's mother’s long-term deception as an outcome shaped entirely by circumstances beyond anyone’s ability to alter.
D. The person believed the situation could have been different if the person's mother had chosen to act differently, seeing her as the one shaping these circumstances.
E. Not clear
```

Correct answer: **D. The person believed the situation could have been different if the person's mother had chosen to act differently, seeing her as the one shaping these circumstances.**

Options:

- **A.** The person interpreted the person's mother’s long-term control over communication as a circumstance that could not easily have been altered by anyone involved.
- **B.** The person interpreted the event as influenced by the person's mother’s deliberate choices to control communication and shape narratives within the family.
- **C.** The person interpreted the person's mother’s long-term deception as an outcome shaped entirely by circumstances beyond anyone’s ability to alter.
- **D.** The person believed the situation could have been different if the person's mother had chosen to act differently, seeing her as the one shaping these circumstances. **[CORRECT]**
- **E.** Not clear

---

## 2. `sample_0038`

### Emotion Recognition

Question ID: `sample_0038__emo_baseline_task1_base`

Gold emotion: **Disgust**

<details>
<summary>Dialog / prompt</summary>

```text
You are given a dialog between a experiencer and a responder about an emotionally significant event.

The dialog:

Experiencer: My youngest child tried to eat his poo when we were potty training. I don’t even know how to process what just happened—it was so quick, and I’m still trying to figure out if I missed something that could’ve stopped it.
Responder: Wow, that must have been a lot to take in all at once. What was going through your mind when it happened?
Experiencer: Honestly, my brain just sort of froze for a second—like, is this really happening? Then it was all about stopping him and making sure there wasn’t an even bigger mess to deal with.
Responder: Yeah, it sounds like everything hit you at once, and you had to act fast. How did things go once you jumped into action?
Experiencer: I managed to pull his hand away in time, but I kept looking around, wondering if I’d missed anything or if it was about to get worse. It felt like I was constantly bracing for the next thing.
Responder: That sounds so intense, like you were on high alert the whole time. Did anything else happen after that, or were you able to catch a break?
```

</details>

Options: Anger, Disgust, Fear, Guilt, Joy, Sadness, Shame, Not Clear

### Appraisal Inference

Question ID: `scenario_026__sample_0038__appraisal_inference_base`

Scenario order: `26`

Scenario emotion: **disgust**

<details>
<summary>Conversation shown to annotator</summary>

```text
Experiencer: My youngest child tried to eat his poo when we were potty training. I don’t even know how to process what just happened—it was so quick, and I’m still trying to figure out if I missed something that could’ve stopped it.
Responder: Wow, that must have been a lot to take in all at once. What was going through your mind when it happened?
Experiencer: Honestly, my brain just sort of froze for a second—like, is this really happening? Then it was all about stopping him and making sure there wasn’t an even bigger mess to deal with.
Responder: Yeah, it sounds like everything hit you at once, and you had to act fast. How did things go once you jumped into action?
Experiencer: I managed to pull his hand away in time, but I kept looking around, wondering if I’d missed anything or if it was about to get worse. It felt like I was constantly bracing for the next thing.
Responder: That sounds so intense, like you were on high alert the whole time. Did anything else happen after that, or were you able to catch a break?
```

</details>

#### Q1: `pleasantness`

```text
Scenario 026, Question 1 of 2 for this scenario.

Question: Which interpretation best reflects how **pleasant or unpleasant** the Experiencer finds the situation?

A. The person saw the situation as disturbing and entirely unpleasant, an event the person would rather not have had to witness.
B. The person appraised the event as slightly pleasant due to the brief moment of relief when the person successfully prevented the child from eating the potty contents.
C. The person appraised the event as distinctly positive, feeling a sense of satisfaction in swiftly preventing the child from making a bigger mess.
D. The person appraised the event as somewhat pleasant, noting a small sense of relief that the person managed to intervene before the situation escalated further.
E. Not clear
```

Correct answer: **A. The person saw the situation as disturbing and entirely unpleasant, an event the person would rather not have had to witness.**

Options:

- **A.** The person saw the situation as disturbing and entirely unpleasant, an event the person would rather not have had to witness. **[CORRECT]**
- **B.** The person appraised the event as slightly pleasant due to the brief moment of relief when the person successfully prevented the child from eating the potty contents.
- **C.** The person appraised the event as distinctly positive, feeling a sense of satisfaction in swiftly preventing the child from making a bigger mess.
- **D.** The person appraised the event as somewhat pleasant, noting a small sense of relief that the person managed to intervene before the situation escalated further.
- **E.** Not clear

#### Q2: `responsibility_control`

```text
Scenario 026, Question 2 of 2 for this scenario.

Question: Which interpretation best reflects the Experiencer's sense of **personal responsibility** and **control** over how the situation unfolded?

A. The person believed the person had no real way to anticipate or control the child’s sudden behavior in that moment.
B. The person perceived the situation as one where the person's quick intervention and vigilance were crucial in preventing further escalation or harm.
C. The person viewed the situation as largely out of the person's control, with the child’s sudden and unpredictable actions leaving the person feeling minimally responsible for what unfolded.
D. The person saw oneself as somewhat responsible for monitoring the child’s actions and believed the person had a moderate ability to prevent further mishaps by intervening quickly.
E. Not clear
```

Correct answer: **A. The person believed the person had no real way to anticipate or control the child’s sudden behavior in that moment.**

Options:

- **A.** The person believed the person had no real way to anticipate or control the child’s sudden behavior in that moment. **[CORRECT]**
- **B.** The person perceived the situation as one where the person's quick intervention and vigilance were crucial in preventing further escalation or harm.
- **C.** The person viewed the situation as largely out of the person's control, with the child’s sudden and unpredictable actions leaving the person feeling minimally responsible for what unfolded.
- **D.** The person saw oneself as somewhat responsible for monitoring the child’s actions and believed the person had a moderate ability to prevent further mishaps by intervening quickly.
- **E.** Not clear

---

## 3. `sample_0338`

### Emotion Recognition

Question ID: `sample_0338__emo_baseline_task1_base`

Gold emotion: **Fear**

<details>
<summary>Dialog / prompt</summary>

```text
You are given a dialog between a experiencer and a responder about an emotionally significant event.

The dialog:

Experiencer: It felt like every second stretched out, and I couldn’t stop myself from trying to pick up on anything—any sign—that might tell me what was coming next.
Responder: That sounds like it was really intense, like you were stuck in this constant state of anticipation. What stood out to you the most in those moments?
Experiencer: I think it was how unpredictable everything felt—every jolt, every drop—it was impossible to know if it was about to get better or worse.
Responder: Yeah, that unpredictability sounds like it kept you on edge the whole time. What was going through your mind as it kept shifting like that?
Experiencer: I kept watching the flight attendants, hoping their faces would give something away—like some kind of clue that things were under control—but it was impossible to tell.
Responder: That makes sense, like you were searching for any kind of reassurance but couldn’t find it. Did that make things feel even more uncertain for you?
```

</details>

Options: Anger, Disgust, Fear, Guilt, Joy, Sadness, Shame, Not Clear

### Appraisal Inference

Question ID: `scenario_033__sample_0338__appraisal_inference_base`

Scenario order: `33`

Scenario emotion: **fear**

<details>
<summary>Conversation shown to annotator</summary>

```text
Experiencer: It felt like every second stretched out, and I couldn’t stop myself from trying to pick up on anything—any sign—that might tell me what was coming next.
Responder: That sounds like it was really intense, like you were stuck in this constant state of anticipation. What stood out to you the most in those moments?
Experiencer: I think it was how unpredictable everything felt—every jolt, every drop—it was impossible to know if it was about to get better or worse.
Responder: Yeah, that unpredictability sounds like it kept you on edge the whole time. What was going through your mind as it kept shifting like that?
Experiencer: I kept watching the flight attendants, hoping their faces would give something away—like some kind of clue that things were under control—but it was impossible to tell.
Responder: That makes sense, like you were searching for any kind of reassurance but couldn’t find it. Did that make things feel even more uncertain for you?
```

</details>

#### Q1: `certainty`

```text
Scenario 033, Question 1 of 4 for this scenario.

Question: Which interpretation best reflects how **certain** the Experiencer feels about what is happening?

A. The person interpreted the turbulence as a temporary and expected challenge of flying through dense cloud cover, relying on the flight attendants' calm demeanor as a sign that the situation was manageable.
B. The person felt uncertain about what was happening in the situation.
C. The person interpreted the turbulence as a clear indication of unstable air currents, confidently attributing the plane's movements to external weather conditions visible through the windows.
D. The person interpreted the situation as slightly certain due to observing the flight attendants' calm demeanor, despite the vague announcements and unpredictable turbulence.
E. Not clear
```

Correct answer: **B. The person felt uncertain about what was happening in the situation.**

Options:

- **A.** The person interpreted the turbulence as a temporary and expected challenge of flying through dense cloud cover, relying on the flight attendants' calm demeanor as a sign that the situation was manageable.
- **B.** The person felt uncertain about what was happening in the situation. **[CORRECT]**
- **C.** The person interpreted the turbulence as a clear indication of unstable air currents, confidently attributing the plane's movements to external weather conditions visible through the windows.
- **D.** The person interpreted the situation as slightly certain due to observing the flight attendants' calm demeanor, despite the vague announcements and unpredictable turbulence.
- **E.** Not clear

#### Q2: `effort`

```text
Scenario 033, Question 2 of 4 for this scenario.

Question: Which interpretation best reflects how much **mental or physical **effort**** the Experiencer feels is needed to deal with the situation?

A. The person saw the situation as requiring minimal effort, as the person simply monitored the flight attendants and cockpit sounds without taking any active measures to address the turbulence.
B. The person felt a need to expend a great deal of mental or physical effort to deal with the situation.
C. The person saw the situation as requiring no effort, as the person simply remained seated and passively observed the turbulence without taking any action.
D. The person saw the situation as requiring some effort, such as staying alert to the flight attendants' expressions and monitoring the cockpit sounds for reassurance.
E. Not clear
```

Correct answer: **B. The person felt a need to expend a great deal of mental or physical effort to deal with the situation.**

Options:

- **A.** The person saw the situation as requiring minimal effort, as the person simply monitored the flight attendants and cockpit sounds without taking any active measures to address the turbulence.
- **B.** The person felt a need to expend a great deal of mental or physical effort to deal with the situation. **[CORRECT]**
- **C.** The person saw the situation as requiring no effort, as the person simply remained seated and passively observed the turbulence without taking any action.
- **D.** The person saw the situation as requiring some effort, such as staying alert to the flight attendants' expressions and monitoring the cockpit sounds for reassurance.
- **E.** Not clear

#### Q3: `pleasantness`

```text
Scenario 033, Question 3 of 4 for this scenario.

Question: Which interpretation best reflects how **pleasant or unpleasant** the Experiencer finds the situation?

A. The person appraised the event as somewhat pleasant, finding a small sense of reassurance in the calm demeanor of the flight attendants despite the turbulence.
B. The person felt that the event was not pleasant.
C. The person appraised the turbulence as a thrilling and enjoyable experience, finding the unpredictable movements of the plane exhilarating.
D. The person appraised the event as slightly pleasant due to the relief of seeing calm expressions on the flight attendants' faces despite the turbulence.
E. Not clear
```

Correct answer: **B. The person felt that the event was not pleasant.**

Options:

- **A.** The person appraised the event as somewhat pleasant, finding a small sense of reassurance in the calm demeanor of the flight attendants despite the turbulence.
- **B.** The person felt that the event was not pleasant. **[CORRECT]**
- **C.** The person appraised the turbulence as a thrilling and enjoyable experience, finding the unpredictable movements of the plane exhilarating.
- **D.** The person appraised the event as slightly pleasant due to the relief of seeing calm expressions on the flight attendants' faces despite the turbulence.
- **E.** Not clear

#### Q4: `responsibility_control`

```text
Scenario 033, Question 4 of 4 for this scenario.

Question: Which interpretation best reflects the Experiencer's sense of **personal responsibility** and **control** over how the situation unfolded?

A. The person felt somewhat responsible for staying vigilant and believed the person's attentive monitoring of the flight attendants and cockpit activity could moderately influence the person's preparedness for any potential escalation.
B. The person felt no responsibility for the situation and no ability to influence what was happening.
C. The person interpreted the person's attentive monitoring of the cockpit and flight attendants as a critical means of ensuring the situation remained under control, believing the person's vigilance could influence the outcome of the turbulence.
D. The person perceived the turbulence as a situation largely beyond the person's control, with no actions the person could take to stabilize the plane or alter its erratic movements.
E. Not clear
```

Correct answer: **B. The person felt no responsibility for the situation and no ability to influence what was happening.**

Options:

- **A.** The person felt somewhat responsible for staying vigilant and believed the person's attentive monitoring of the flight attendants and cockpit activity could moderately influence the person's preparedness for any potential escalation.
- **B.** The person felt no responsibility for the situation and no ability to influence what was happening. **[CORRECT]**
- **C.** The person interpreted the person's attentive monitoring of the cockpit and flight attendants as a critical means of ensuring the situation remained under control, believing the person's vigilance could influence the outcome of the turbulence.
- **D.** The person perceived the turbulence as a situation largely beyond the person's control, with no actions the person could take to stabilize the plane or alter its erratic movements.
- **E.** Not clear

---

## 4. `sample_0133`

### Emotion Recognition

Question ID: `sample_0133__emo_baseline_task1_base`

Gold emotion: **Guilt**

<details>
<summary>Dialog / prompt</summary>

```text
You are given a dialog between a experiencer and a responder about an emotionally significant event.

The dialog:

Experiencer: I didn't thank my parent enough. It's been sitting with me, the way they looked at me and how I could've said more—something that felt right, felt full.
Responder: Sounds like that moment really stayed with you, especially the way they looked at you. What else comes to mind about it?
Experiencer: I keep hearing their voice in my head, the way they spoke—it was steady, but there was something beneath it, like they were hoping I'd say something more. I can’t stop wondering why I held back.
Responder: It seems like their voice and that unspoken feeling are really sticking with you. What do you think was holding you back?
Experiencer: I think I was afraid of saying it wrong, or not enough—like if I tried to put it into words, it wouldn’t match what I meant, and it wouldn’t mean as much to them as I wanted it to.
Responder: It sounds like you were carrying a lot of pressure to make sure your words felt as meaningful as what you were feeling inside. What’s it like to sit with that now?
```

</details>

Options: Anger, Disgust, Fear, Guilt, Joy, Sadness, Shame, Not Clear

### Appraisal Inference

Question ID: `scenario_052__sample_0133__appraisal_inference_base`

Scenario order: `52`

Scenario emotion: **guilt**

<details>
<summary>Conversation shown to annotator</summary>

```text
Experiencer: I didn't thank my parent enough. It's been sitting with me, the way they looked at me and how I could've said more—something that felt right, felt full.
Responder: Sounds like that moment really stayed with you, especially the way they looked at you. What else comes to mind about it?
Experiencer: I keep hearing their voice in my head, the way they spoke—it was steady, but there was something beneath it, like they were hoping I'd say something more. I can’t stop wondering why I held back.
Responder: It seems like their voice and that unspoken feeling are really sticking with you. What do you think was holding you back?
Experiencer: I think I was afraid of saying it wrong, or not enough—like if I tried to put it into words, it wouldn’t match what I meant, and it wouldn’t mean as much to them as I wanted it to.
Responder: It sounds like you were carrying a lot of pressure to make sure your words felt as meaningful as what you were feeling inside. What’s it like to sit with that now?
```

</details>

#### Q1: `pleasantness`

```text
Scenario 052, Question 1 of 3 for this scenario.

Question: Which interpretation best reflects how **pleasant or unpleasant** the Experiencer finds the situation?

A. The person appraised the event as somewhat pleasant, appreciating the supportive atmosphere and the person's parent’s patient demeanor, even though the person later felt some regret about unspoken words.
B. The person appraised the event as only slightly pleasant, noting the supportive atmosphere but feeling a lingering dissatisfaction with the person's unspoken thoughts.
C. The person appraised the event as distinctly positive, appreciating the supportive atmosphere and the person's parent’s patient demeanor.
D. The person felt that failing to express enough gratitude left a lingering sense of regret and dissatisfaction with the person's actions.
E. Not clear
```

Correct answer: **D. The person felt that failing to express enough gratitude left a lingering sense of regret and dissatisfaction with the person's actions.**

Options:

- **A.** The person appraised the event as somewhat pleasant, appreciating the supportive atmosphere and the person's parent’s patient demeanor, even though the person later felt some regret about unspoken words.
- **B.** The person appraised the event as only slightly pleasant, noting the supportive atmosphere but feeling a lingering dissatisfaction with the person's unspoken thoughts.
- **C.** The person appraised the event as distinctly positive, appreciating the supportive atmosphere and the person's parent’s patient demeanor.
- **D.** The person felt that failing to express enough gratitude left a lingering sense of regret and dissatisfaction with the person's actions. **[CORRECT]**
- **E.** Not clear

#### Q2: `responsibility_control`

```text
Scenario 052, Question 2 of 3 for this scenario.

Question: Which interpretation best reflects the Experiencer's sense of **personal responsibility** and **control** over how the situation unfolded?

A. The person recognized that the person's own hesitation or oversight directly contributed to the missed opportunity to thank the person's parent more fully.
B. The person saw oneself as a passive participant in the conversation, feeling that the tone and direction were shaped more by the person's parent’s demeanor than by the person's own actions or choices.
C. The person saw oneself as moderately responsible for the conversation’s direction, recognizing the person's chance to express more but feeling limited in fully shaping its outcome.
D. The person perceived the situation as shaped entirely by the person's parent’s unspoken hopes and demeanor, leaving the person feeling neither accountable for nor capable of altering the course of the conversation.
E. Not clear
```

Correct answer: **A. The person recognized that the person's own hesitation or oversight directly contributed to the missed opportunity to thank the person's parent more fully.**

Options:

- **A.** The person recognized that the person's own hesitation or oversight directly contributed to the missed opportunity to thank the person's parent more fully. **[CORRECT]**
- **B.** The person saw oneself as a passive participant in the conversation, feeling that the tone and direction were shaped more by the person's parent’s demeanor than by the person's own actions or choices.
- **C.** The person saw oneself as moderately responsible for the conversation’s direction, recognizing the person's chance to express more but feeling limited in fully shaping its outcome.
- **D.** The person perceived the situation as shaped entirely by the person's parent’s unspoken hopes and demeanor, leaving the person feeling neither accountable for nor capable of altering the course of the conversation.
- **E.** Not clear

#### Q3: `circumstance`

```text
Scenario 052, Question 3 of 3 for this scenario.

Question: From the Experiencer's perspective, which interpretation best reflects whether the situation could have been **changed or influenced by anyone**?

A. The person interpreted the outcome as something that could have been influenced by the person's own choice to express the person's thoughts more fully during the conversation.
B. The person interpreted the conversation as shaped entirely by unchangeable circumstances, such as the person's parent’s unspoken hopes and the quiet, supportive setting.
C. The person interpreted the quiet and supportive setting, along with the person's parent’s patient demeanor, as circumstances that made it difficult for anyone to significantly alter the course of the conversation.
D. The person believed that the person could have changed the outcome by choosing to express more gratitude in that specific moment.
E. Not clear
```

Correct answer: **D. The person believed that the person could have changed the outcome by choosing to express more gratitude in that specific moment.**

Options:

- **A.** The person interpreted the outcome as something that could have been influenced by the person's own choice to express the person's thoughts more fully during the conversation.
- **B.** The person interpreted the conversation as shaped entirely by unchangeable circumstances, such as the person's parent’s unspoken hopes and the quiet, supportive setting.
- **C.** The person interpreted the quiet and supportive setting, along with the person's parent’s patient demeanor, as circumstances that made it difficult for anyone to significantly alter the course of the conversation.
- **D.** The person believed that the person could have changed the outcome by choosing to express more gratitude in that specific moment. **[CORRECT]**
- **E.** Not clear

---

## 5. `sample_0733`

### Emotion Recognition

Question ID: `sample_0733__emo_baseline_task1_base`

Gold emotion: **Joy**

<details>
<summary>Dialog / prompt</summary>

```text
You are given a dialog between a experiencer and a responder about an emotionally significant event.

The dialog:

Experiencer: I was on holiday and saw the sea for the first time. It felt like everything aligned perfectly, and all I had to do was stand there and take it in—just endless beauty stretching out in front of me.
Responder: That sounds incredible, like a moment that just takes your breath away. What stood out to you the most about it?
Experiencer: The way the horizon met the sky so sharply—it was like the world had been drawn with the clearest lines, and I couldn’t look away from how vast and alive it all felt.
Responder: That image sounds so vivid, like it left a real mark on you. How did it feel to just stand there and take it all in?
Experiencer: It felt effortless, like I didn’t need to do anything but exist in that moment—the waves, the light, everything just seemed to flow around me, and I could simply be part of it.
Responder: That sounds so peaceful, like you were completely in tune with everything around you. What was it like to feel that way?
```

</details>

Options: Anger, Disgust, Fear, Guilt, Joy, Sadness, Shame, Not Clear

### Appraisal Inference

Question ID: `scenario_065__sample_0733__appraisal_inference_base`

Scenario order: `65`

Scenario emotion: **joy**

<details>
<summary>Conversation shown to annotator</summary>

```text
Experiencer: I was on holiday and saw the sea for the first time. It felt like everything aligned perfectly, and all I had to do was stand there and take it in—just endless beauty stretching out in front of me.
Responder: That sounds incredible, like a moment that just takes your breath away. What stood out to you the most about it?
Experiencer: The way the horizon met the sky so sharply—it was like the world had been drawn with the clearest lines, and I couldn’t look away from how vast and alive it all felt.
Responder: That image sounds so vivid, like it left a real mark on you. How did it feel to just stand there and take it all in?
Experiencer: It felt effortless, like I didn’t need to do anything but exist in that moment—the waves, the light, everything just seemed to flow around me, and I could simply be part of it.
Responder: That sounds so peaceful, like you were completely in tune with everything around you. What was it like to feel that way?
```

</details>

#### Q1: `attention`

```text
Scenario 065, Question 1 of 6 for this scenario.

Question: Which interpretation best reflects how much further **attention** the Experiencer wants to give to what happened?

A. The person felt drawn to the sea, as if its endless motion and allure demanded the person's full, ongoing focus.
B. The person appreciated the calming view of the sea but felt no strong urge to linger or deeply immerse oneself in the scene.
C. The person felt no urge to linger mentally on the scene, as the view of the sea seemed complete and required no further focus.
D. The person briefly appreciated the view of the sea but felt no strong pull to linger or deeply engage with the scene.
E. Not clear
```

Correct answer: **A. The person felt drawn to the sea, as if its endless motion and allure demanded the person's full, ongoing focus.**

Options:

- **A.** The person felt drawn to the sea, as if its endless motion and allure demanded the person's full, ongoing focus. **[CORRECT]**
- **B.** The person appreciated the calming view of the sea but felt no strong urge to linger or deeply immerse oneself in the scene.
- **C.** The person felt no urge to linger mentally on the scene, as the view of the sea seemed complete and required no further focus.
- **D.** The person briefly appreciated the view of the sea but felt no strong pull to linger or deeply engage with the scene.
- **E.** Not clear

#### Q2: `certainty`

```text
Scenario 065, Question 2 of 6 for this scenario.

Question: Which interpretation best reflects how **certain** the Experiencer feels about what is happening?

A. The person encountered the sea as something obvious and unmistakable, with no confusion about what stretched before the person.
B. The person interpreted the scene as somewhat clear, recognizing the shoreline and waves but feeling unsure about the broader significance of the moment.
C. The person interpreted the scene as unclear, unsure if the vast expanse of water before the person was part of the sea or something else entirely.
D. The person interpreted the scene as somewhat unclear, as the vastness of the sea and horizon provided little concrete information about what might happen next.
E. Not clear
```

Correct answer: **A. The person encountered the sea as something obvious and unmistakable, with no confusion about what stretched before the person.**

Options:

- **A.** The person encountered the sea as something obvious and unmistakable, with no confusion about what stretched before the person. **[CORRECT]**
- **B.** The person interpreted the scene as somewhat clear, recognizing the shoreline and waves but feeling unsure about the broader significance of the moment.
- **C.** The person interpreted the scene as unclear, unsure if the vast expanse of water before the person was part of the sea or something else entirely.
- **D.** The person interpreted the scene as somewhat unclear, as the vastness of the sea and horizon provided little concrete information about what might happen next.
- **E.** Not clear

#### Q3: `effort`

```text
Scenario 065, Question 3 of 6 for this scenario.

Question: Which interpretation best reflects how much **mental or physical **effort**** the Experiencer feels is needed to deal with the situation?

A. The person felt that the person's experience required no strain—just being present was enough to take in the scene.
B. The person saw the situation as requiring minimal effort, such as the short walk to the shoreline to enjoy the view.
C. The person found it demanding to navigate the shoreline and maintain focus on the vast sea, requiring significant mental and physical effort to fully engage with the scene.
D. The person saw the situation as requiring some effort, as the person had to plan the trip months in advance and research the person's dream destination.
E. Not clear
```

Correct answer: **A. The person felt that the person's experience required no strain—just being present was enough to take in the scene.**

Options:

- **A.** The person felt that the person's experience required no strain—just being present was enough to take in the scene. **[CORRECT]**
- **B.** The person saw the situation as requiring minimal effort, such as the short walk to the shoreline to enjoy the view.
- **C.** The person found it demanding to navigate the shoreline and maintain focus on the vast sea, requiring significant mental and physical effort to fully engage with the scene.
- **D.** The person saw the situation as requiring some effort, as the person had to plan the trip months in advance and research the person's dream destination.
- **E.** Not clear

#### Q4: `pleasantness`

```text
Scenario 065, Question 4 of 6 for this scenario.

Question: Which interpretation best reflects how **pleasant or unpleasant** the Experiencer finds the situation?

A. The person found the sight deeply enjoyable, an uplifting experience unmatched by any prior scenery the person had encountered.
B. The person appraised the event as mildly enjoyable, appreciating the clear views of the sea but feeling the experience lacked a deeper emotional impact.
C. The person appraised the event as lacking pleasantness, as the repetitive crashing of the waves felt monotonous rather than enjoyable.
D. The person appraised the event as only slightly pleasant, noting the clear views of the sea but feeling that the experience lacked excitement or novelty.
E. Not clear
```

Correct answer: **A. The person found the sight deeply enjoyable, an uplifting experience unmatched by any prior scenery the person had encountered.**

Options:

- **A.** The person found the sight deeply enjoyable, an uplifting experience unmatched by any prior scenery the person had encountered. **[CORRECT]**
- **B.** The person appraised the event as mildly enjoyable, appreciating the clear views of the sea but feeling the experience lacked a deeper emotional impact.
- **C.** The person appraised the event as lacking pleasantness, as the repetitive crashing of the waves felt monotonous rather than enjoyable.
- **D.** The person appraised the event as only slightly pleasant, noting the clear views of the sea but feeling that the experience lacked excitement or novelty.
- **E.** Not clear

#### Q5: `responsibility_control`

```text
Scenario 065, Question 5 of 6 for this scenario.

Question: Which interpretation best reflects the Experiencer's sense of **personal responsibility** and **control** over how the situation unfolded?

A. The person saw catching the person's first glimpse of the sea as a direct outcome of the person's own choices, a moment brought about through the person's planning and efforts.
B. The person saw oneself as somewhat responsible for creating the moment by choosing the destination and timing, but felt the person's ability to influence the unfolding scene was limited to simply observing the natural beauty.
C. The person perceived the scene as entirely beyond the person's control, with the natural beauty of the shoreline and waves unfolding independently of any actions the person had taken.
D. The person saw the scene as largely shaped by external factors, with the person's role limited to observing the natural beauty rather than influencing or creating it.
E. Not clear
```

Correct answer: **A. The person saw catching the person's first glimpse of the sea as a direct outcome of the person's own choices, a moment brought about through the person's planning and efforts.**

Options:

- **A.** The person saw catching the person's first glimpse of the sea as a direct outcome of the person's own choices, a moment brought about through the person's planning and efforts. **[CORRECT]**
- **B.** The person saw oneself as somewhat responsible for creating the moment by choosing the destination and timing, but felt the person's ability to influence the unfolding scene was limited to simply observing the natural beauty.
- **C.** The person perceived the scene as entirely beyond the person's control, with the natural beauty of the shoreline and waves unfolding independently of any actions the person had taken.
- **D.** The person saw the scene as largely shaped by external factors, with the person's role limited to observing the natural beauty rather than influencing or creating it.
- **E.** Not clear

#### Q6: `circumstance`

```text
Scenario 065, Question 6 of 6 for this scenario.

Question: From the Experiencer's perspective, which interpretation best reflects whether the situation could have been **changed or influenced by anyone**?

A. The person interpreted the serene scene at the shoreline as entirely shaped by natural forces beyond anyone's control.
B. The person recognized that while the person's trip itself was planned, external factors like the timing and weather created the perfect environment for this first encounter.
C. The person interpreted the serene experience at the shoreline as a result of the person's deliberate planning and choice of destination, which could have been different if the person had chosen another location or time.
D. The person interpreted the serene scene at the shoreline as shaped by natural conditions, such as the ideal weather and the rhythmic waves, which no one could have easily altered.
E. Not clear
```

Correct answer: **B. The person recognized that while the person's trip itself was planned, external factors like the timing and weather created the perfect environment for this first encounter.**

Options:

- **A.** The person interpreted the serene scene at the shoreline as entirely shaped by natural forces beyond anyone's control.
- **B.** The person recognized that while the person's trip itself was planned, external factors like the timing and weather created the perfect environment for this first encounter. **[CORRECT]**
- **C.** The person interpreted the serene experience at the shoreline as a result of the person's deliberate planning and choice of destination, which could have been different if the person had chosen another location or time.
- **D.** The person interpreted the serene scene at the shoreline as shaped by natural conditions, such as the ideal weather and the rhythmic waves, which no one could have easily altered.
- **E.** Not clear

---

## 6. `sample_0401`

### Emotion Recognition

Question ID: `sample_0401__emo_baseline_task1_base`

Gold emotion: **Sadness**

<details>
<summary>Dialog / prompt</summary>

```text
You are given a dialog between a experiencer and a responder about an emotionally significant event.

The dialog:

Experiencer: It feels like everything shifted so quickly, and now there's this heavy silence where he used to be.
Responder: That sounds really hard—like the silence is its own kind of presence. What's that been like for you?
Experiencer: It’s been overwhelming, trying to hold everything together while feeling how much is missing—like the air’s heavier, and no matter what I do, it doesn’t lift.
Responder: That sounds exhausting, like you’re carrying so much all at once. What’s it been like trying to push through that?
Experiencer: It’s been a constant pull between doing what needs to be done and wanting to just stop and sit with it all—but there’s no room to pause when others are leaning on you.
Responder: That sounds like such a tough balance, feeling pulled in both directions. How do you manage when it feels like there’s no space for yourself?
```

</details>

Options: Anger, Disgust, Fear, Guilt, Joy, Sadness, Shame, Not Clear

### Appraisal Inference

Question ID: `scenario_079__sample_0401__appraisal_inference_base`

Scenario order: `79`

Scenario emotion: **sadness**

<details>
<summary>Conversation shown to annotator</summary>

```text
Experiencer: It feels like everything shifted so quickly, and now there's this heavy silence where he used to be.
Responder: That sounds really hard—like the silence is its own kind of presence. What's that been like for you?
Experiencer: It’s been overwhelming, trying to hold everything together while feeling how much is missing—like the air’s heavier, and no matter what I do, it doesn’t lift.
Responder: That sounds exhausting, like you’re carrying so much all at once. What’s it been like trying to push through that?
Experiencer: It’s been a constant pull between doing what needs to be done and wanting to just stop and sit with it all—but there’s no room to pause when others are leaning on you.
Responder: That sounds like such a tough balance, feeling pulled in both directions. How do you manage when it feels like there’s no space for yourself?
```

</details>

#### Q1: `attention`

```text
Scenario 079, Question 1 of 5 for this scenario.

Question: Which interpretation best reflects how much further **attention** the Experiencer wants to give to what happened?

A. The person felt compelled to stay engaged with the event, unable to set aside the sorrow and nostalgia that continually pulled the person's focus back.
B. The person focused briefly on the widow's isolation before turning the person's attention back to managing funeral arrangements.
C. The person felt a desire to step away from the funeral's emotional weight and avoid dwelling further on the memories and loss.
D. The person focused on comforting the widow and supporting attendees but did not dwell deeply on the memories shared during the funeral.
E. Not clear
```

Correct answer: **A. The person felt compelled to stay engaged with the event, unable to set aside the sorrow and nostalgia that continually pulled the person's focus back.**

Options:

- **A.** The person felt compelled to stay engaged with the event, unable to set aside the sorrow and nostalgia that continually pulled the person's focus back. **[CORRECT]**
- **B.** The person focused briefly on the widow's isolation before turning the person's attention back to managing funeral arrangements.
- **C.** The person felt a desire to step away from the funeral's emotional weight and avoid dwelling further on the memories and loss.
- **D.** The person focused on comforting the widow and supporting attendees but did not dwell deeply on the memories shared during the funeral.
- **E.** Not clear

#### Q2: `effort`

```text
Scenario 079, Question 2 of 5 for this scenario.

Question: Which interpretation best reflects how much **mental or physical **effort**** the Experiencer feels is needed to deal with the situation?

A. The emotional and logistical demands of the situation felt draining and relentless, requiring sustained energy to process and respond.
B. The person saw the situation as requiring minimal effort, as the person's tasks during the funeral were straightforward and manageable despite the emotional weight of the day.
C. The person saw the situation as requiring minimal effort, as the person's actions during the funeral, such as arranging practical matters and offering comfort, felt straightforward and manageable.
D. The person saw the situation as requiring moderate effort, such as managing funeral arrangements and offering emotional support to attendees.
E. Not clear
```

Correct answer: **A. The emotional and logistical demands of the situation felt draining and relentless, requiring sustained energy to process and respond.**

Options:

- **A.** The emotional and logistical demands of the situation felt draining and relentless, requiring sustained energy to process and respond. **[CORRECT]**
- **B.** The person saw the situation as requiring minimal effort, as the person's tasks during the funeral were straightforward and manageable despite the emotional weight of the day.
- **C.** The person saw the situation as requiring minimal effort, as the person's actions during the funeral, such as arranging practical matters and offering comfort, felt straightforward and manageable.
- **D.** The person saw the situation as requiring moderate effort, such as managing funeral arrangements and offering emotional support to attendees.
- **E.** Not clear

#### Q3: `pleasantness`

```text
Scenario 079, Question 3 of 5 for this scenario.

Question: Which interpretation best reflects how **pleasant or unpleasant** the Experiencer finds the situation?

A. The person felt the event was deeply sorrowful, emphasizing the loss and pain rather than any sense of peace or relief.
B. The person appraised the event as somewhat pleasant due to the heartfelt stories shared about the man, which brought moments of warmth amidst the sadness.
C. The person appraised the funeral as a deeply positive experience, cherishing the shared memories and the opportunity to honor the man’s life.
D. The person appraised the event as slightly pleasant due to the comforting stories shared about the man, despite the overall sorrow and difficulty of the day.
E. Not clear
```

Correct answer: **A. The person felt the event was deeply sorrowful, emphasizing the loss and pain rather than any sense of peace or relief.**

Options:

- **A.** The person felt the event was deeply sorrowful, emphasizing the loss and pain rather than any sense of peace or relief. **[CORRECT]**
- **B.** The person appraised the event as somewhat pleasant due to the heartfelt stories shared about the man, which brought moments of warmth amidst the sadness.
- **C.** The person appraised the funeral as a deeply positive experience, cherishing the shared memories and the opportunity to honor the man’s life.
- **D.** The person appraised the event as slightly pleasant due to the comforting stories shared about the man, despite the overall sorrow and difficulty of the day.
- **E.** Not clear

#### Q4: `responsibility_control`

```text
Scenario 079, Question 4 of 5 for this scenario.

Question: Which interpretation best reflects the Experiencer's sense of **personal responsibility** and **control** over how the situation unfolded?

A. The person experienced the event as completely beyond the person's ability to influence, with no actions seeming capable of changing the widow’s grief or the reality of the man’s passing.
B. The person saw oneself as somewhat responsible for supporting the widow and believed the person had a limited but meaningful ability to ease her distress during the funeral.
C. The person saw oneself as deeply responsible for ensuring the funeral proceeded smoothly and believed the person's actions, like comforting the widow and organizing tasks, significantly shaped the day’s events.
D. The person saw oneself as having minimal involvement in causing the man’s passing and felt unable to meaningfully alter the widow’s visible struggle during the funeral.
E. Not clear
```

Correct answer: **A. The person experienced the event as completely beyond the person's ability to influence, with no actions seeming capable of changing the widow’s grief or the reality of the man’s passing.**

Options:

- **A.** The person experienced the event as completely beyond the person's ability to influence, with no actions seeming capable of changing the widow’s grief or the reality of the man’s passing. **[CORRECT]**
- **B.** The person saw oneself as somewhat responsible for supporting the widow and believed the person had a limited but meaningful ability to ease her distress during the funeral.
- **C.** The person saw oneself as deeply responsible for ensuring the funeral proceeded smoothly and believed the person's actions, like comforting the widow and organizing tasks, significantly shaped the day’s events.
- **D.** The person saw oneself as having minimal involvement in causing the man’s passing and felt unable to meaningfully alter the widow’s visible struggle during the funeral.
- **E.** Not clear

#### Q5: `circumstance`

```text
Scenario 079, Question 5 of 5 for this scenario.

Question: From the Experiencer's perspective, which interpretation best reflects whether the situation could have been **changed or influenced by anyone**?

A. The person viewed the man’s passing as inevitable, shaped entirely by uncontrollable circumstances beyond anyone’s ability to prevent or change.
B. The person interpreted the outcome as something that might have been prevented if the man’s illness had been managed differently or addressed earlier.
C. The person interpreted the outcome as potentially preventable, given the illness had been known and might have been managed differently with earlier or more effective intervention.
D. The person interpreted the man’s death as largely shaped by the progression of his illness, which had worsened despite medical efforts and could not easily have been altered.
E. Not clear
```

Correct answer: **A. The person viewed the man’s passing as inevitable, shaped entirely by uncontrollable circumstances beyond anyone’s ability to prevent or change.**

Options:

- **A.** The person viewed the man’s passing as inevitable, shaped entirely by uncontrollable circumstances beyond anyone’s ability to prevent or change. **[CORRECT]**
- **B.** The person interpreted the outcome as something that might have been prevented if the man’s illness had been managed differently or addressed earlier.
- **C.** The person interpreted the outcome as potentially preventable, given the illness had been known and might have been managed differently with earlier or more effective intervention.
- **D.** The person interpreted the man’s death as largely shaped by the progression of his illness, which had worsened despite medical efforts and could not easily have been altered.
- **E.** Not clear

---

## 7. `sample_0934`

### Emotion Recognition

Question ID: `sample_0934__emo_baseline_task1_base`

Gold emotion: **Shame**

<details>
<summary>Dialog / prompt</summary>

```text
You are given a dialog between a experiencer and a responder about an emotionally significant event.

The dialog:

Experiencer: I gave a cheque to the managing agent which did not cover all I owed. I keep wondering if I should’ve said more right then, or if it’s better to wait for them to decide how to handle it.
Responder: Sounds like you’re stuck thinking about whether you should’ve done something differently in that moment. What’s been running through your mind about it?
Experiencer: I keep replaying the moment, trying to figure out if I should’ve explained more upfront or asked about their policies right away, but I also didn’t want to risk making it worse by saying the wrong thing.
Responder: It seems like you’re going back and forth on whether saying more would’ve helped or maybe made things harder. What feels the most unclear to you about it?
Experiencer: What’s unclear is whether they’ll even accept it or if I’ll have to come up with something else entirely—I can’t tell what they’re thinking, and that’s making it harder to figure out my next move.
Responder: Not knowing how they’ll react sounds frustrating and makes it hard to plan. What’s standing out to you the most about their possible response?
```

</details>

Options: Anger, Disgust, Fear, Guilt, Joy, Sadness, Shame, Not Clear

### Appraisal Inference

Question ID: `scenario_104__sample_0934__appraisal_inference_base`

Scenario order: `104`

Scenario emotion: **shame**

<details>
<summary>Conversation shown to annotator</summary>

```text
Experiencer: I gave a cheque to the managing agent which did not cover all I owed. I keep wondering if I should’ve said more right then, or if it’s better to wait for them to decide how to handle it.
Responder: Sounds like you’re stuck thinking about whether you should’ve done something differently in that moment. What’s been running through your mind about it?
Experiencer: I keep replaying the moment, trying to figure out if I should’ve explained more upfront or asked about their policies right away, but I also didn’t want to risk making it worse by saying the wrong thing.
Responder: It seems like you’re going back and forth on whether saying more would’ve helped or maybe made things harder. What feels the most unclear to you about it?
Experiencer: What’s unclear is whether they’ll even accept it or if I’ll have to come up with something else entirely—I can’t tell what they’re thinking, and that’s making it harder to figure out my next move.
Responder: Not knowing how they’ll react sounds frustrating and makes it hard to plan. What’s standing out to you the most about their possible response?
```

</details>

#### Q1: `certainty`

```text
Scenario 104, Question 1 of 2 for this scenario.

Question: Which interpretation best reflects how **certain** the Experiencer feels about what is happening?

A. The person felt unsure about how the managing agent would handle the incomplete payment or what actions might follow in resolving the owed amount.
B. The person interpreted the situation as somewhat clear, noting that the managing agent's consultation of the policy sheet suggested external rules might guide the decision.
C. The person interpreted the situation as somewhat predictable, noting that the managing agent's consultation of the policy sheet suggested external guidelines would likely determine the outcome.
D. The person interpreted the situation as straightforward, confidently concluding that the managing agent's consultation of the policy sheet indicated a clear procedural next step.
E. Not clear
```

Correct answer: **A. The person felt unsure about how the managing agent would handle the incomplete payment or what actions might follow in resolving the owed amount.**

Options:

- **A.** The person felt unsure about how the managing agent would handle the incomplete payment or what actions might follow in resolving the owed amount. **[CORRECT]**
- **B.** The person interpreted the situation as somewhat clear, noting that the managing agent's consultation of the policy sheet suggested external rules might guide the decision.
- **C.** The person interpreted the situation as somewhat predictable, noting that the managing agent's consultation of the policy sheet suggested external guidelines would likely determine the outcome.
- **D.** The person interpreted the situation as straightforward, confidently concluding that the managing agent's consultation of the policy sheet indicated a clear procedural next step.
- **E.** Not clear

#### Q2: `pleasantness`

```text
Scenario 104, Question 2 of 2 for this scenario.

Question: Which interpretation best reflects how **pleasant or unpleasant** the Experiencer finds the situation?

A. The person regarded the experience as uncomfortable, as handing over a cheque that did not fully cover the debt drew attention to an unresolved financial issue.
B. The person appraised the event as only slightly pleasant, noting the managing agent's calm demeanor but feeling uneasy about the unresolved outcome.
C. The person appraised the event as somewhat pleasant, appreciating the managing agent's apparent effort to consult guidelines, even though the outcome remained uncertain.
D. The person appraised the event as very pleasant, finding reassurance in the managing agent's calm demeanor and the possibility of a favorable resolution guided by clear policies.
E. Not clear
```

Correct answer: **A. The person regarded the experience as uncomfortable, as handing over a cheque that did not fully cover the debt drew attention to an unresolved financial issue.**

Options:

- **A.** The person regarded the experience as uncomfortable, as handing over a cheque that did not fully cover the debt drew attention to an unresolved financial issue. **[CORRECT]**
- **B.** The person appraised the event as only slightly pleasant, noting the managing agent's calm demeanor but feeling uneasy about the unresolved outcome.
- **C.** The person appraised the event as somewhat pleasant, appreciating the managing agent's apparent effort to consult guidelines, even though the outcome remained uncertain.
- **D.** The person appraised the event as very pleasant, finding reassurance in the managing agent's calm demeanor and the possibility of a favorable resolution guided by clear policies.
- **E.** Not clear

# Weak/Partial Cue Overlap: GPT-4o vs DeepSeek

Both primary lists use the gpt-4o-mini conservative cue coverage judge standard.

- GPT-4o weak/partial: 65
- DeepSeek weak/partial (gpt-4o-mini judge): 65
- overlap: 25 (38.5% of GPT-4o weak; 38.5% of DeepSeek weak)
- GPT-4o-only weak/partial: 40
- DeepSeek-only weak/partial: 40

## Overlap

- `sample_0096__to_disgust`: target=disgust, gpt4o_pred=Not Clear, converted=(pleasantness=0, attention=0), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=weak_or_missing_cue
- `sample_0109__to_disgust`: target=disgust, gpt4o_pred=sadness, converted=(pleasantness=0, attention=0), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0205__to_anger`: target=anger, gpt4o_pred=guilt, converted=(effort=3, circumstance=0), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0208__to_sadness`: target=sadness, gpt4o_pred=guilt, converted=(responsibility_control=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0209__to_sadness`: target=sadness, gpt4o_pred=guilt, converted=(responsibility_control=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0223__to_sadness`: target=sadness, gpt4o_pred=guilt, converted=(responsibility_control=0, circumstance=3), gpt4o_status=weak_or_missing_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0224__to_disgust`: target=disgust, gpt4o_pred=Not Clear, converted=(pleasantness=0, attention=0), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=weak_or_missing_cue
- `sample_0241__to_sadness`: target=sadness, gpt4o_pred=shame, converted=(responsibility_control=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0269__to_sadness`: target=sadness, gpt4o_pred=guilt, converted=(effort=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0285__to_sadness`: target=sadness, gpt4o_pred=fear, converted=(effort=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0291__to_fear`: target=fear, gpt4o_pred=sadness, converted=(certainty=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0406__to_sadness`: target=sadness, gpt4o_pred=shame, converted=(responsibility_control=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0424__to_disgust`: target=disgust, gpt4o_pred=Not Clear, converted=(pleasantness=0, attention=0), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=weak_or_missing_cue
- `sample_0427__to_disgust`: target=disgust, gpt4o_pred=shame, converted=(pleasantness=0, attention=0), gpt4o_status=weak_or_missing_cue, deepseek_status=weak_or_missing_cue
- `sample_0473__to_sadness`: target=sadness, gpt4o_pred=anger, converted=(effort=0, circumstance=3), gpt4o_status=weak_or_missing_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0527__to_anger`: target=anger, gpt4o_pred=sadness, converted=(effort=3, circumstance=0), gpt4o_status=weak_or_missing_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0539__to_sadness`: target=sadness, gpt4o_pred=anger, converted=(effort=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0585__to_sadness`: target=sadness, gpt4o_pred=Not Clear, converted=(responsibility_control=0, circumstance=3), gpt4o_status=weak_or_missing_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0609__to_anger`: target=anger, gpt4o_pred=fear, converted=(certainty=3, circumstance=0), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0614__to_fear`: target=fear, gpt4o_pred=anger, converted=(certainty=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0634__to_sadness`: target=sadness, gpt4o_pred=guilt, converted=(responsibility_control=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0675__to_fear`: target=fear, gpt4o_pred=sadness, converted=(certainty=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0678__to_sadness`: target=sadness, gpt4o_pred=disgust, converted=(effort=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0781__to_disgust`: target=disgust, gpt4o_pred=sadness, converted=(pleasantness=0, attention=0), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue
- `sample_0806__to_fear`: target=fear, gpt4o_pred=sadness, converted=(certainty=0, circumstance=3), gpt4o_status=partial_or_ambiguous_cue, deepseek_status=partial_or_ambiguous_cue

## GPT-4o Weak/Partial Only

- `sample_0069__to_sadness`: target=sadness, gpt4o_pred=guilt, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0070__to_sadness`: target=sadness, gpt4o_pred=shame, converted=(responsibility_control=0, circumstance=3), status=weak_or_missing_cue
- `sample_0183__to_disgust`: target=disgust, gpt4o_pred=anger, converted=(pleasantness=0, attention=0), status=weak_or_missing_cue
- `sample_0273__to_sadness`: target=sadness, gpt4o_pred=anger, converted=(effort=0, circumstance=3), status=weak_or_missing_cue
- `sample_0288__to_sadness`: target=sadness, gpt4o_pred=fear, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0352__to_sadness`: target=sadness, gpt4o_pred=anger, converted=(effort=0, circumstance=3), status=weak_or_missing_cue
- `sample_0367__to_fear`: target=fear, gpt4o_pred=anger, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0370__to_anger`: target=anger, gpt4o_pred=fear, converted=(certainty=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0403__to_fear`: target=fear, gpt4o_pred=anger, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0410__to_anger`: target=anger, gpt4o_pred=sadness, converted=(certainty=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0447__to_sadness`: target=sadness, gpt4o_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0462__to_sadness`: target=sadness, gpt4o_pred=fear, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0463__to_shame`: target=shame, gpt4o_pred=guilt, converted=(responsibility_control=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0570__to_sadness`: target=sadness, gpt4o_pred=Not Clear, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0588__to_disgust`: target=disgust, gpt4o_pred=sadness, converted=(pleasantness=0, attention=0), status=weak_or_missing_cue
- `sample_0590__to_anger`: target=anger, gpt4o_pred=fear, converted=(certainty=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0615__to_sadness`: target=sadness, gpt4o_pred=Not Clear, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0636__to_sadness`: target=sadness, gpt4o_pred=disgust, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0651__to_fear`: target=fear, gpt4o_pred=anger, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0676__to_anger`: target=anger, gpt4o_pred=fear, converted=(certainty=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0682__to_sadness`: target=sadness, gpt4o_pred=Not Clear, converted=(responsibility_control=0, circumstance=3), status=weak_or_missing_cue
- `sample_0689__to_disgust`: target=disgust, gpt4o_pred=sadness, converted=(pleasantness=0, attention=0), status=partial_or_ambiguous_cue
- `sample_0718__to_sadness`: target=sadness, gpt4o_pred=shame, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0720__to_disgust`: target=disgust, gpt4o_pred=Not Clear, converted=(pleasantness=0, attention=0), status=partial_or_ambiguous_cue
- `sample_0721__to_fear`: target=fear, gpt4o_pred=anger, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0732__to_sadness`: target=sadness, gpt4o_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0763__to_disgust`: target=disgust, gpt4o_pred=anger, converted=(pleasantness=0, attention=0), status=weak_or_missing_cue
- `sample_0774__to_fear`: target=fear, gpt4o_pred=sadness, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0791__to_sadness`: target=sadness, gpt4o_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0813__to_sadness`: target=sadness, gpt4o_pred=shame, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0831__to_sadness`: target=sadness, gpt4o_pred=guilt, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0834__to_fear`: target=fear, gpt4o_pred=Frustration, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0840__to_disgust`: target=disgust, gpt4o_pred=anger, converted=(pleasantness=0, attention=0), status=weak_or_missing_cue
- `sample_0864__to_sadness`: target=sadness, gpt4o_pred=guilt, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0869__to_sadness`: target=sadness, gpt4o_pred=disgust, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0882__to_sadness`: target=sadness, gpt4o_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0886__to_fear`: target=fear, gpt4o_pred=anger, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0887__to_disgust`: target=disgust, gpt4o_pred=Not Clear, converted=(pleasantness=0, attention=0), status=partial_or_ambiguous_cue
- `sample_0899__to_fear`: target=fear, gpt4o_pred=sadness, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0906__to_sadness`: target=sadness, gpt4o_pred=fear, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue

## DeepSeek Weak/Partial Only

- `sample_0016__to_sadness`: target=sadness, deepseek_pred=shame, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0065__to_sadness`: target=sadness, deepseek_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0069__to_fear`: target=fear, deepseek_pred=guilt, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0072__to_anger`: target=anger, deepseek_pred=guilt, converted=(effort=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0084__to_anger`: target=anger, deepseek_pred=fear, converted=(certainty=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0099__to_anger`: target=anger, deepseek_pred=guilt, converted=(effort=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0110__to_sadness`: target=sadness, deepseek_pred=guilt, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0113__to_sadness`: target=sadness, deepseek_pred=fear, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0151__to_disgust`: target=disgust, deepseek_pred=sadness, converted=(pleasantness=0, attention=0), status=partial_or_ambiguous_cue
- `sample_0154__to_sadness`: target=sadness, deepseek_pred=guilt, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0165__to_disgust`: target=disgust, deepseek_pred=sadness, converted=(pleasantness=0, attention=0), status=weak_or_missing_cue
- `sample_0195__to_sadness`: target=sadness, deepseek_pred=guilt, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0236__to_sadness`: target=sadness, deepseek_pred=fear, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0319__to_anger`: target=anger, deepseek_pred=fear, converted=(certainty=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0354__to_fear`: target=fear, deepseek_pred=shame, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0384__to_sadness`: target=sadness, deepseek_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0420__to_disgust`: target=disgust, deepseek_pred=sadness, converted=(pleasantness=0, attention=0), status=weak_or_missing_cue
- `sample_0423__to_sadness`: target=sadness, deepseek_pred=shame, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0465__to_fear`: target=fear, deepseek_pred=anger, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0473__to_fear`: target=fear, deepseek_pred=anger, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0476__to_sadness`: target=sadness, deepseek_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0498__to_sadness`: target=sadness, deepseek_pred=shame, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0505__to_sadness`: target=sadness, deepseek_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0508__to_disgust`: target=disgust, deepseek_pred=anger, converted=(pleasantness=0, attention=0), status=partial_or_ambiguous_cue
- `sample_0509__to_anger`: target=anger, deepseek_pred=sadness, converted=(effort=3, circumstance=0), status=partial_or_ambiguous_cue
- `sample_0555__to_disgust`: target=disgust, deepseek_pred=sadness, converted=(pleasantness=0, attention=0), status=partial_or_ambiguous_cue
- `sample_0597__to_sadness`: target=sadness, deepseek_pred=guilt, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0614__to_sadness`: target=sadness, deepseek_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0693__to_disgust`: target=disgust, deepseek_pred=sadness, converted=(pleasantness=0, attention=0), status=partial_or_ambiguous_cue
- `sample_0721__to_sadness`: target=sadness, deepseek_pred=anger, converted=(effort=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0759__to_sadness`: target=sadness, deepseek_pred=guilt, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0818__to_fear`: target=fear, deepseek_pred=sadness, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0837__to_fear`: target=fear, deepseek_pred=anger, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0848__to_sadness`: target=sadness, deepseek_pred=guilt, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0861__to_disgust`: target=disgust, deepseek_pred=sadness, converted=(pleasantness=0, attention=0), status=weak_or_missing_cue
- `sample_0872__to_sadness`: target=sadness, deepseek_pred=guilt, converted=(responsibility_control=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0882__to_fear`: target=fear, deepseek_pred=anger, converted=(certainty=0, circumstance=3), status=partial_or_ambiguous_cue
- `sample_0908__to_disgust`: target=disgust, deepseek_pred=sadness, converted=(pleasantness=0, attention=0), status=partial_or_ambiguous_cue
- `sample_0924__to_anger`: target=anger, deepseek_pred=sadness, converted=(effort=3, circumstance=0), status=weak_or_missing_cue
- `sample_0926__to_anger`: target=anger, deepseek_pred=sadness, converted=(effort=3, circumstance=0), status=partial_or_ambiguous_cue

## Reference: GPT-4o Weak vs DeepSeek Manual Weak

- DeepSeek manual weak/missing: 46
- overlap with GPT-4o weak/partial: 20 (30.8% of GPT-4o weak; 43.5% of DeepSeek manual weak)

Overlap with manual DeepSeek weak list:
- `sample_0070__to_sadness`: target=sadness, gpt4o_pred=shame
- `sample_0096__to_disgust`: target=disgust, gpt4o_pred=Not Clear
- `sample_0109__to_disgust`: target=disgust, gpt4o_pred=sadness
- `sample_0205__to_anger`: target=anger, gpt4o_pred=guilt
- `sample_0208__to_sadness`: target=sadness, gpt4o_pred=guilt
- `sample_0223__to_sadness`: target=sadness, gpt4o_pred=guilt
- `sample_0241__to_sadness`: target=sadness, gpt4o_pred=shame
- `sample_0406__to_sadness`: target=sadness, gpt4o_pred=shame
- `sample_0424__to_disgust`: target=disgust, gpt4o_pred=Not Clear
- `sample_0427__to_disgust`: target=disgust, gpt4o_pred=shame
- `sample_0473__to_sadness`: target=sadness, gpt4o_pred=anger
- `sample_0539__to_sadness`: target=sadness, gpt4o_pred=anger
- `sample_0676__to_anger`: target=anger, gpt4o_pred=fear
- `sample_0678__to_sadness`: target=sadness, gpt4o_pred=disgust
- `sample_0689__to_disgust`: target=disgust, gpt4o_pred=sadness
- `sample_0718__to_sadness`: target=sadness, gpt4o_pred=shame
- `sample_0720__to_disgust`: target=disgust, gpt4o_pred=Not Clear
- `sample_0813__to_sadness`: target=sadness, gpt4o_pred=shame
- `sample_0864__to_sadness`: target=sadness, gpt4o_pred=guilt
- `sample_0869__to_sadness`: target=sadness, gpt4o_pred=disgust

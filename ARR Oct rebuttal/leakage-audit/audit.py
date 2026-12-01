"""Run from the repository root with the archived congruent output directory as argv[1]."""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

out = Path(__file__).resolve().parent
archive = Path(sys.argv[1])
emotions = {
    'joy': 'joy joys joyful joyfully joyous joyously happiness happy happily happier happiest',
    'sadness': 'sadness sad sadly sadder saddest saddened',
    'anger': 'anger angers angered angry angrily angrier angriest',
    'fear': 'fear fears feared fearing fearful fearfully afraid scared',
    'disgust': 'disgust disgusts disgusted disgusting disgustingly',
    'shame': 'shame shames shamed ashamed shameful shamefully',
    'guilt': 'guilt guilty guiltily guiltier guiltiest',
}
dimensions = ['attention', 'certainty', 'effort', 'pleasantness', 'responsibility', 'control', 'circumstance', 'circumstances']
labels = {word: label for label, words in emotions.items() for word in words.split()}
pattern = re.compile(r'\b(?:' + '|'.join([*labels, *dimensions]) + r')\b', re.I)

def read(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]

eligible = {r['id'] for f in Path('dataset').glob('unflagged_*.jsonl') for r in read(f)}
conditions = [
    ('congruent', archive/'dialog/gpt4o/dialog.jsonl', archive/'evaluation/task1/gpt-4o.jsonl', 771),
    ('incongruent', Path('atypical/dialog/dialogs.jsonl'), Path('atypical/evaluation/task1/gpt-4o.jsonl'), 275),
]
rows = []
for condition, dialogues, predictions, expected in conditions:
    gold = {r['sample_id']: r['golden_emotion'] for r in read(predictions) if condition == 'incongruent' or r['sample_id'] in eligible}
    results = {r['sample_id']: r for r in read(predictions)}
    accuracy = Counter()
    seen = set()
    counts = Counter()
    for d in read(dialogues):
        sid = d['scenario_id']
        if sid not in gold:
            continue
        assert sid not in seen and gold[sid] == d['emotion']
        seen.add(sid)
        flags = set()
        for n, turn in enumerate(d['conversation'], 1):
            for role, utterance in turn.items():
                for m in pattern.finditer(utterance):
                    word = m.group().lower()
                    kind = ('gold' if labels[word] == gold[sid] else 'other_emotion') if word in labels else 'dimension_term'
                    flags.add(kind)
                    if word in labels:
                        flags.add('any_emotion')
                        if word in {*emotions, 'happiness'}:
                            flags.add('literal_label')
                    rows.append([condition, sid, gold[sid], n, role, kind, word, utterance])
        counts.update(flags)
        for subset in ['all'] + ([] if 'any_emotion' in flags else ['no_emotion_word']):
            accuracy[subset, 'total'] += 1
            accuracy[subset, 'correct'] += int(results[sid]['prediction'])
    assert seen == set(gold) and len(seen) == expected
    print(condition, len(seen), dict(counts), dict(accuracy))
with (out/'lexical-hits.tsv').open('w') as f:
    w = csv.writer(f, delimiter='\t')
    w.writerow(['condition','sample_id','gold','turn','role','kind','word','utterance'])
    w.writerows(rows)

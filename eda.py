"""Exploratory analysis: what makes a report urgent? Writes outputs/eda.json"""
import sys, os, json, re
sys.path.insert(0, 'src')
import pandas as pd
from textnorm import prep
from rules import HAZARD, ESCALATION
tr = pd.concat([pd.read_csv(f'data/{s}.csv', encoding='utf-8-sig') for s in ['train', 'dev']])
X = tr.text.map(prep)
def rate(mask): return {'with': round(float(tr.urgent[mask].mean()), 3), 'without': round(float(tr.urgent[~mask].mean()), 3), 'n_with': int(mask.sum())}
out = {
 'n': len(tr), 'urgent_rate_train': round(float(pd.read_csv('data/train.csv', encoding='utf-8-sig').urgent.mean()), 3),
 'urgent_rate_dev': round(float(pd.read_csv('data/dev.csv', encoding='utf-8-sig').urgent.mean()), 3),
 'dept_counts': tr.department.value_counts().to_dict(),
 'urgent_by_dept': tr.groupby('department').urgent.mean().round(3).to_dict(),
 'urgent_by_channel': tr.groupby('channel').urgent.mean().round(3).to_dict(),
 'urgent_by_photo': {str(k): v for k, v in tr.groupby('has_photo').urgent.mean().round(3).items()},
 'pressure_words': {
    'بسرعة': rate(tr.text.str.contains('بسرعة')),
    'emoji 😡': rate(tr.text.str.contains('😡')),
    'صار لها شهر': rate(tr.text.str.contains('صار لها شهر')),
    'ولا أحد تحرك': rate(tr.text.str.contains('ولا أحد تحرك')),
 },
 'hazard_signals': {k: rate(X.str.contains(p)) for k, p in {**HAZARD, **ESCALATION}.items() if X.str.contains(p).any()},
 'test_quirks': {'english_mixed': int(pd.read_csv('data/test.csv', encoding='utf-8-sig').text.str.contains('[A-Za-z]{3,}').sum())},
}
os.makedirs('outputs', exist_ok=True)
json.dump(out, open('outputs/eda.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))

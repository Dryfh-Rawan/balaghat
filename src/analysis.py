"""Numbers for the analysis and evaluation tabs (computed from data/ and outputs/metrics.json)."""
import os, json
import pandas as pd

WORDS = ['حادث', 'مكشوف', 'تحترق', 'طايح', 'خطر', 'دخلت البيوت', 'الأطفال', 'بسرعة', '😡', 'صار لها شهر']
HAZARD = {'حادث', 'مكشوف', 'تحترق', 'طايح', 'خطر', 'دخلت البيوت', 'الأطفال'}

# Zero-shot only (OpenRouter, google/gemini-3.8-flash) on dev, from our Colab notebook
ZERO_SHOT_DEV = {'dept_accuracy': 0.94, 'urgent_recall': 0.96, 'cost': 34}
ZERO_SHOT_TH = [(0.00, 0, 7, 2, 34), (0.86, 2, 6, 2, 34), (0.91, 5, 5, 2, 35), (0.96, 74, 3, 0, 80), (0.99, 114, 0, 0, 114), (1.01, 124, 0, 0, 124)]


def load(root):
    R = lambda f: pd.read_csv(os.path.join(root, 'data', f + '.csv'), encoding='utf-8-sig')
    return R('train'), R('dev'), R('test')


def eda(root):
    tr, dv, te = load(root)
    words = []
    for w in WORDS:
        has = tr.text.str.contains(w, regex=False)
        words.append((w, int(has.sum()), float(tr[has].urgent.mean()) if has.any() else 0.0, w in HAZARD))
    return {
        'sizes': (len(tr), len(dv), len(te)),
        'dept_counts': tr.department.value_counts(),
        'urgent_train': float(tr.urgent.mean()), 'urgent_dev': float(dv.urgent.mean()),
        'urgent_by_dept': tr.groupby('department').urgent.mean().sort_values(ascending=False),
        'words': words,
        'by_channel': tr.groupby('channel').urgent.mean().sort_values(ascending=False),
        'by_photo': tr.groupby('has_photo').urgent.mean(),
        'dup_train': int(tr.text.duplicated().sum()),
        'empty_district': (int(tr.district.isna().sum()), int(te.district.isna().sum())),
        'english_test': int(te.text.str.contains('[a-zA-Z]').sum()),
    }


def metrics(root):
    return json.load(open(os.path.join(root, 'outputs', 'metrics.json'), encoding='utf-8'))

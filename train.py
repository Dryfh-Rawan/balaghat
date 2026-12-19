"""Train, evaluate on dev, choose cost-minimising thresholds, write submission.
Usage: python train.py
"""
import sys, json, itertools, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))
import numpy as np, pandas as pd
from sklearn.model_selection import GroupKFold
from sklearn.metrics import classification_report, f1_score, confusion_matrix
from model import ReportClassifier
from costs import COSTS, total_cost
from textnorm import core, normalize_ar

R = lambda f: pd.read_csv(f'data/{f}.csv', encoding='utf-8-sig')
tr, dv, te = R('train'), R('dev'), R('test')
os.makedirs('outputs', exist_ok=True)

def search(P, pu, reasons, clf, yd, yu):
    best = None
    for dc in np.arange(0, 0.96, 0.05):
        for um in np.arange(0.3, 1.001, 0.05):
            for ur in np.arange(0.0, um + 1e-9, 0.05):
                th = {'dept_conf': dc, 'urgent_ml': um, 'urgent_review': ur}
                c = total_cost(clf.decide(P, pu, reasons, th), yd, yu)
                if best is None or c < best[0] - 1e-9:
                    best = (c, {k: round(float(v), 2) for k, v in th.items()})
    return best

# 1) Grouped CV on train+dev: each fold holds out whole complaint templates -> simulates NEW kinds of reports
al = pd.concat([tr, dv]).reset_index(drop=True)
groups = al.text.map(lambda t: normalize_ar(core(t)))
oof_P = np.zeros((len(al), 7)); oof_u = np.zeros(len(al)); oof_r = [None] * len(al)
ug = np.array(sorted(groups.unique()))
fold_of = dict(zip(ug, np.random.RandomState(0).permutation(len(ug)) % 5))  # same folds on every sklearn version
fold = groups.map(fold_of).values
for k in range(5):
    a, b = np.where(fold != k)[0], np.where(fold == k)[0]
    m = ReportClassifier().fit(al.text.iloc[a], al.department.iloc[a], al.urgent.iloc[a])
    P, pu, rs = m.raw_scores(al.text.iloc[b])
    oof_P[b], oof_u[b] = P, pu
    for i, r in zip(b, rs): oof_r[i] = r
ref = m  # classes order is identical (all 7 depts in every fold)
cost_cv, th = search(oof_P, oof_u, oof_r, ref, al.department, al.urgent)
print('cost-optimal thresholds (grouped CV):', th, 'cost', cost_cv)

def summarize(name, dec, yd, yu):
    pdp = np.array([d['department'] for d in dec]); pur = np.array([d['urgent'] for d in dec])
    auto = np.array([d['route'] == 'تلقائي' for d in dec])
    n = len(dec)
    s = {
        'set': name, 'n': n,
        'dept_accuracy': round(float((pdp == yd).mean()), 3),
        'dept_macro_f1': round(float(f1_score(yd, pdp, average='macro')), 3),
        'urgent_recall': round(float(pur[yu == 1].mean()), 3),
        'urgent_precision': round(float(yu[pur == 1].mean()), 3) if pur.sum() else None,
        'urgent_f1': round(float(f1_score(yu, pur)), 3),
        'auto_rate': round(float(auto.mean()), 3),
        'auto_dept_accuracy': round(float((pdp[auto] == yd[auto]).mean()), 3) if auto.any() else None,
        'cost': total_cost(dec, yd, yu),
        'cost_all_auto': total_cost([dict(d, route='تلقائي') for d in dec], yd, yu),
        'cost_all_human': n * COSTS['human_review'],
    }
    return s

cv_dec = ref.decide(oof_P, oof_u, oof_r, th)
cv_sum = summarize('grouped_cv_unseen_templates', cv_dec, al.department.values, al.urgent.values)

# 2) Classic split: train on train, evaluate on dev
m = ReportClassifier(th).fit(tr.text, tr.department, tr.urgent)
dev_dec = m.predict(dv.text)
dev_sum = summarize('dev', dev_dec, dv.department.values, dv.urgent.values)
pd_dev = [d['department'] for d in dev_dec]
print(classification_report(dv.department, pd_dev, digits=3))
labels = list(m.dept_model.classes_)
cm = confusion_matrix(dv.department, pd_dev, labels=labels).tolist()

# ML-only and rules-only ablations on dev (urgency)
P, pu, rs = m.raw_scores(dv.text)
abl = {
    'ml_only@0.5': round(float(f1_score(dv.urgent, pu >= .5)), 3),
    'rules_only': round(float(f1_score(dv.urgent, [bool(r) for r in rs])), 3),
    'hybrid': dev_sum['urgent_f1'],
}

# threshold curve for slides (dept_conf sweep with other thresholds fixed) on grouped CV
curve = []
for dc in np.arange(0, 0.96, 0.05):
    t2 = dict(th, dept_conf=round(float(dc), 2))
    dec = ref.decide(oof_P, oof_u, oof_r, t2)
    curve.append({'dept_conf': round(float(dc), 2), 'cost': total_cost(dec, al.department, al.urgent),
                  'auto_rate': round(float(np.mean([d['route'] == 'تلقائي' for d in dec])), 3)})

# 3) Final model on train+dev -> test submission
final = ReportClassifier(th).fit(al.text, al.department, al.urgent)
final.save('outputs/model.joblib')
te_dec = final.predict(te.text)
sub = pd.DataFrame({'report_id': te.report_id,
                    'department': [d['department'] for d in te_dec],
                    'urgent': [d['urgent'] for d in te_dec],
                    'route': ['auto' if d['route'] == 'تلقائي' else 'human' for d in te_dec]})
sub.to_csv('outputs/submission.csv', index=False, encoding='utf-8-sig')
det = te.copy()
for k in ['dept_confidence', 'urgency_score', 'urgency_reasons', 'route', 'route_reasons']:
    det[k] = [d[k] if not isinstance(d[k], list) else '، '.join(d[k]) for d in te_dec]
det['department_pred'] = sub.department; det['urgent_pred'] = sub.urgent
det.to_csv('outputs/test_predictions_detailed.csv', index=False, encoding='utf-8-sig')

metrics = {'thresholds': th, 'costs': COSTS, 'dev': dev_sum, 'grouped_cv': cv_sum, 'urgency_ablation_dev': abl,
           'dev_confusion': {'labels': labels, 'matrix': cm}, 'threshold_curve': curve,
           'test': {'n': len(te), 'auto_rate': round(float((sub.route == 'auto').mean()), 3),
                    'urgent_rate': round(float(sub.urgent.mean()), 3),
                    'dept_counts': sub.department.value_counts().to_dict()}}
json.dump(metrics, open('outputs/metrics.json', 'w'), ensure_ascii=False, indent=2)
print(json.dumps({k: metrics[k] for k in ['thresholds', 'dev', 'grouped_cv', 'urgency_ablation_dev', 'test']}, ensure_ascii=False, indent=1))

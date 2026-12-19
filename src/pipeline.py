"""Full decision flow: classifier -> (if unsure) LLM second opinion -> auto or employee."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from model import ReportClassifier
import llm

LLM_MIN_CONF = 0.8

class Pipeline:
    def __init__(self, model_path):
        try:
            self.clf = ReportClassifier.load(model_path)
            self.clf.predict(['اختبار'])  # fails if the file came from another scikit-learn version
        except Exception as e:
            print(f'[model] could not load {model_path} ({type(e).__name__}); retraining from data/ ...')
            self.clf = self._retrain(model_path)

    @staticmethod
    def _retrain(model_path):
        import json, pandas as pd
        root = os.path.dirname(os.path.dirname(os.path.abspath(model_path)))
        th = None
        try:
            th = json.load(open(os.path.join(root, 'outputs', 'metrics.json'), encoding='utf-8'))['thresholds']
        except Exception:
            pass
        df = pd.concat([pd.read_csv(os.path.join(root, 'data', f + '.csv'), encoding='utf-8-sig') for f in ('train', 'dev')])
        clf = ReportClassifier(th).fit(df.text, df.department, df.urgent)
        try:
            clf.save(model_path)
        except Exception:
            pass
        return clf

    def run(self, texts, use_llm=True):
        decs = self.clf.predict(texts)
        for t, d in zip(texts, decs):
            d['llm'] = None
            if d['route'] != 'موظف' or not (use_llm and llm.enabled()):
                continue
            try:
                o = llm.classify(t)
            except Exception as e:  # network / quota problems must never block a report
                d['route_reasons'].append(f'تعذّر الاتصال بالنموذج اللغوي: {type(e).__name__}')
                continue
            d['llm'] = o
            if not o:
                continue
            top3 = [c for c, _ in d['top3']]
            if o['confidence'] >= LLM_MIN_CONF and o['department'] in top3:
                d['department'] = o['department']
                d['urgent'] = int(bool(d['urgency_reasons']) or o['urgent'])
                d['route'] = 'تلقائي'
                d['route_reasons'] = ['حسمه النموذج اللغوي (OpenRouter)']
        return decs

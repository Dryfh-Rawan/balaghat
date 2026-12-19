"""Hybrid classifier: TF-IDF + keyword features (department), rules + ML (urgency), cost-based routing."""
import numpy as np, joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline, make_union
from sklearn.preprocessing import FunctionTransformer
from textnorm import prep
from rules import urgency_reasons, dept_keyword_hits, DEPT_KEYWORDS

DEPTS = list(DEPT_KEYWORDS)
LEX_W = 2.0

def lexicon_features(X):
    return np.array([[LEX_W * (d in dept_keyword_hits(x)) for d in DEPTS] for x in X])

def _pipe():
    feats = make_union(
        TfidfVectorizer(analyzer='char_wb', ngram_range=(2, 5), sublinear_tf=True),
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
        FunctionTransformer(lexicon_features))
    return make_pipeline(feats, LogisticRegression(C=3, max_iter=4000, class_weight='balanced'))

# Default thresholds; train.py overwrites them with the cost-optimal values.
DEFAULT_TH = {'dept_conf': 0.5, 'urgent_ml': 0.8, 'urgent_review': 0.3}

class ReportClassifier:
    def __init__(self, thresholds=None):
        self.th = dict(DEFAULT_TH, **(thresholds or {}))

    def fit(self, texts, departments, urgent):
        X = [prep(t) for t in texts]
        self.dept_model = _pipe().fit(X, departments)
        self.urg_model = _pipe().fit(X, urgent)
        return self

    def raw_scores(self, texts):
        """Model outputs before thresholds: dept probs, ML urgency prob, rule reasons."""
        X = [prep(t) for t in texts]
        P = self.dept_model.predict_proba(X)
        pu = self.urg_model.predict_proba(X)[:, list(self.urg_model.classes_).index(1)]
        reasons = [urgency_reasons(x) for x in X]
        return P, pu, reasons

    def decide(self, P, pu, reasons, th=None):
        th = th or self.th
        classes = self.dept_model.classes_
        out = []
        for p, u, r in zip(P, pu, reasons):
            k = int(np.argmax(p)); conf = float(p[k]); dept = classes[k]
            urgent = bool(r) or u >= th['urgent_ml']
            why = []
            if conf < th['dept_conf']:
                why.append('القسم غير مؤكد')
            if not r and th['urgent_review'] <= u < th['urgent_ml']:
                why.append('الاستعجال غير مؤكد')
            out.append({
                'department': dept, 'dept_confidence': round(conf, 3),
                'urgent': int(urgent), 'urgency_score': round(1.0 if r else float(u), 3),
                'urgency_reasons': r, 'route': 'موظف' if why else 'تلقائي', 'route_reasons': why,
                'top3': [(classes[i], round(float(p[i]), 3)) for i in np.argsort(-p)[:3]],
            })
        return out

    def predict(self, texts):
        return self.decide(*self.raw_scores(texts))

    def save(self, path):
        joblib.dump(self, path)

    @staticmethod
    def load(path):
        return joblib.load(path)

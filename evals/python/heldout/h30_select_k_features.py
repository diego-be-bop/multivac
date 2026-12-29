CATEGORY = "data"
LIBS = ["numpy", "scikit-learn"]
ENTRY = "select_features"
PROMPT = """Implement `select_features(X, y, ks: list[int]) -> tuple[int, float, list[int]]` using scikit-learn.

y is binary. For each k in `ks` evaluate the Pipeline StandardScaler -> SelectKBest(f_classif,
k=k) -> LogisticRegression(max_iter=1000) (other parameters default) with
StratifiedKFold(n_splits=5, shuffle=True, random_state=0), scoring by ROC AUC (mean over the 5
folds). Pick the k with the highest mean AUC (smallest k on ties, difference below 1e-12).
Then fit the pipeline with that k on ALL the data and return
(best_k, best_mean_auc as a Python float, sorted list of the column indices chosen by
SelectKBest as Python ints).

Example: on a dataset with 3 informative features out of 20, the returned indices usually
include the informative columns and best_mean_auc is above 0.8.
"""
REFERENCE = r'''
from sklearn.feature_selection import SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

def _pipe(k):
    return Pipeline([("scale", StandardScaler()), ("sel", SelectKBest(f_classif, k=k)),
                     ("clf", LogisticRegression(max_iter=1000))])

def select_features(X, y, ks):
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    best = None
    for k in sorted(ks):
        s = float(cross_val_score(_pipe(k), X, y, cv=cv, scoring="roc_auc").mean())
        if best is None or s > best[1] + 1e-12:
            best = (k, s)
    p = _pipe(best[0]).fit(X, y)
    idx = sorted(int(i) for i in p.named_steps["sel"].get_support(indices=True))
    return best[0], best[1], idx
'''


def check(f):
    import numpy as np
    from sklearn.datasets import load_breast_cancer, make_classification
    from sklearn.feature_selection import f_classif
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.model_selection import StratifiedKFold
    from sklearn.preprocessing import StandardScaler

    def expected(X, y, ks):
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
        res = []
        for k in ks:
            aucs = []
            for tr, te in cv.split(X, y):
                sc = StandardScaler().fit(X[tr])
                Xtr, Xte = sc.transform(X[tr]), sc.transform(X[te])
                F, _ = f_classif(Xtr, y[tr])
                cols = np.sort(np.argsort(-F, kind="stable")[:k])
                m = LogisticRegression(max_iter=1000).fit(Xtr[:, cols], y[tr])
                aucs.append(roc_auc_score(y[te], m.predict_proba(Xte[:, cols])[:, 1]))
            res.append((float(np.mean(aucs)), k))
        top = max(s for s, _ in res)
        bk = min(k for s, k in res if s > top - 1e-12)
        F, _ = f_classif(StandardScaler().fit_transform(X), y)
        return bk, top, sorted(int(i) for i in np.argsort(-F, kind="stable")[:bk])

    X, y = make_classification(n_samples=400, n_features=20, n_informative=3, n_redundant=0,
                               shuffle=False, random_state=130)
    for ks in ([1, 2, 3, 5, 10, 20], [20, 3]):
        k, s, idx = f(X, y, ks)
        ek, es, eidx = expected(X, y, ks)
        assert int(k) == ek and abs(float(s) - es) < 1e-6 and [int(i) for i in idx] == eidx, (ks, k, s, idx, ek, es, eidx)
        assert isinstance(s, float)
    X, y = load_breast_cancer(return_X_y=True)
    k, s, idx = f(X, y, [2, 5, 10])
    ek, es, eidx = expected(X, y, [2, 5, 10])
    assert int(k) == ek and abs(float(s) - es) < 1e-6 and [int(i) for i in idx] == eidx, (k, s, idx, ek, es, eidx)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = []  # the prompt describes a dataset but gives no concrete data

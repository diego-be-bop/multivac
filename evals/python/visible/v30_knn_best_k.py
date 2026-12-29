CATEGORY = "data"
LIBS = ["numpy", "scikit-learn"]
ENTRY = "best_k"
PROMPT = """Implement `best_k(X, y, candidates: list[int]) -> tuple[int, float]` using scikit-learn.

Choose the number of neighbours k for a k-nearest-neighbours classifier by cross-validation:
for every k in `candidates` evaluate a Pipeline made of StandardScaler followed by
KNeighborsClassifier(n_neighbors=k) (all other parameters default) with 5-fold
StratifiedKFold(n_splits=5, shuffle=True, random_state=0) and accuracy as the score. Return
(best_k, best_mean_accuracy) where best_mean_accuracy is the mean of the 5 fold accuracies as
a Python float; if several k tie (difference below 1e-12), return the smallest k.

Example: with the iris dataset and candidates [1, 5, 15] the function returns one of the
candidates and a mean accuracy above 0.9.
"""
REFERENCE = r'''
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def best_k(X, y, candidates):
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
    best = None
    for k in sorted(candidates):
        model = make_pipeline(StandardScaler(), KNeighborsClassifier(n_neighbors=k))
        score = float(cross_val_score(model, X, y, cv=cv, scoring="accuracy").mean())
        if best is None or score > best[1] + 1e-12:
            best = (k, score)
    return best
'''


def check(f):
    import numpy as np
    from sklearn.datasets import load_iris, make_classification
    from sklearn.model_selection import StratifiedKFold
    from sklearn.neighbors import KNeighborsClassifier
    from sklearn.preprocessing import StandardScaler

    def expected(X, y, cands):
        cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=0)
        res = []
        for k in cands:
            accs = []
            for tr, te in cv.split(X, y):
                sc = StandardScaler().fit(X[tr])
                m = KNeighborsClassifier(n_neighbors=k).fit(sc.transform(X[tr]), y[tr])
                accs.append(float((m.predict(sc.transform(X[te])) == y[te]).mean()))
            res.append((float(np.mean(accs)), k))
        top = max(s for s, _ in res)
        return min(k for s, k in res if s > top - 1e-12), top

    X, y = load_iris(return_X_y=True)
    for cands in ([1, 5, 15], [15, 3, 7, 1], [9]):
        k, s = f(X, y, cands)
        ek, es = expected(X, y, cands)
        assert int(k) == ek and abs(float(s) - es) < 1e-9, (cands, k, s, ek, es)
    X, y = make_classification(n_samples=300, n_features=8, n_informative=4, random_state=30)
    X[:, 0] *= 1000
    cands = [1, 3, 5, 11, 21, 41]
    k, s = f(X, y, cands)
    ek, es = expected(X, y, cands)
    assert int(k) == ek and abs(float(s) - es) < 1e-9, (k, s, ek, es)
    assert isinstance(s, float)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
def _v30_args():
    from sklearn.datasets import load_iris
    X, y = load_iris(return_X_y=True)
    return (X, y, [1, 5, 15])


# "returns one of the candidates and a mean accuracy above 0.9"
EXAMPLES = [(_v30_args, None)]
EXAMPLE_CMP = lambda got, expected: got[0] in (1, 5, 15) and float(got[1]) > 0.9

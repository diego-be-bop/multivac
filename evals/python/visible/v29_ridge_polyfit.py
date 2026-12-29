CATEGORY = "data"
LIBS = ["numpy"]
ENTRY = "ridge_polyfit"
PROMPT = """Implement `ridge_polyfit(x, y, degree: int, lam: float) -> numpy.ndarray` using numpy only
(no scikit-learn, no numpy.polyfit).

Fit a polynomial of the given degree to the points (x, y) by minimizing
    sum_i (y_i - p(x_i))**2 + lam * sum_{j>=1} c_j**2
where p(x) = c_0 + c_1 x + ... + c_d x**d: the intercept c_0 is NOT penalized. Return the
coefficients ordered from the highest power to the constant term (the same order as
numpy.polyfit / numpy.polyval), as a float array of length degree+1. With lam = 0 the result
must match ordinary least squares. Raise ValueError if lam < 0 or degree < 0.

Example:
ridge_polyfit([0, 1, 2, 3], [1, 3, 5, 7], 1, 0.0) -> array([2., 1.])
"""
REFERENCE = r'''
import numpy as np

def ridge_polyfit(x, y, degree, lam):
    if lam < 0 or degree < 0:
        raise ValueError("invalid arguments")
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    X = np.vander(x, degree + 1, increasing=True)
    P = lam * np.eye(degree + 1)
    P[0, 0] = 0.0
    c = np.linalg.lstsq(X.T @ X + P, X.T @ y, rcond=None)[0]
    return c[::-1]
'''


def check(f):
    import numpy as np
    assert np.allclose(f([0, 1, 2, 3], [1, 3, 5, 7], 1, 0.0), [2.0, 1.0])
    for bad in [(1, -1.0), (-1, 0.0)]:
        try:
            f([0, 1], [0, 1], *bad)
            raise AssertionError("ValueError expected")
        except ValueError:
            pass
    rng = np.random.default_rng(29)
    for _ in range(40):
        n = int(rng.integers(6, 30))
        d = int(rng.integers(0, 4))
        x = rng.uniform(-3, 3, n)
        y = np.polyval(rng.normal(size=d + 1), x) + rng.normal(scale=0.3, size=n)
        assert np.allclose(f(x, y, d, 0.0), np.polyfit(x, y, d), atol=1e-6)
        lam = float(rng.uniform(0.1, 50))
        X = np.vander(x, d + 1)
        P = lam * np.eye(d + 1)
        P[-1, -1] = 0.0
        exp = np.linalg.solve(X.T @ X + P, X.T @ y)
        got = np.asarray(f(list(x), list(y), d, lam), dtype=float)
        assert got.shape == (d + 1,) and np.allclose(got, exp, atol=1e-6), (d, lam)
    x = np.linspace(-1, 1, 50)
    big = np.asarray(f(x, 5 + 0 * x, 3, 1e6), dtype=float)
    assert abs(big[-1] - 5) < 1e-3 and np.allclose(big[:-1], 0, atol=1e-3), "intercept must not be penalized"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([0, 1, 2, 3], [1, 3, 5, 7], 1, 0.0), [2.0, 1.0])]
EXAMPLE_CMP = "approx"

CATEGORY = "data"
LIBS = ["numpy", "scipy"]
ENTRY = "fit_decay"
PROMPT = """Implement `fit_decay(t, y) -> tuple[float, float, float]` using numpy and scipy.

The measurements follow (with noise) the model y = a * exp(-b * t) + c with a > 0, b > 0.
Return the least-squares estimates (a, b, c) as Python floats, i.e. the parameters that
minimize sum_i (y_i - a*exp(-b*t_i) - c)**2. The time values t are non-negative, unsorted,
and span at least a few multiples of 1/b; b can be anywhere between 0.01 and 10 and the scale
of t changes accordingly, so choose sensible initial guesses from the data (a fixed starting
point like (1, 1, 0) does not always converge).

Example: t = 0..10, y = 5*exp(-0.7 t) + 2 exactly -> (5.0, 0.7, 2.0) (up to rounding).
"""
REFERENCE = r'''
import numpy as np
from scipy.optimize import curve_fit

def fit_decay(t, y):
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    order = np.argsort(t)
    t, y = t[order], y[order]
    c0 = y[-len(y) // 5:].mean()
    a0 = max(y[0] - c0, 1e-6)
    target = c0 + a0 / np.e
    idx = int(np.argmax(y <= target)) if np.any(y <= target) else len(t) - 1
    tau = max(t[idx] - t[0], (t[-1] - t[0]) / 10, 1e-9)
    p0 = (a0, 1.0 / tau, c0)
    model = lambda tt, a, b, c: a * np.exp(-b * tt) + c
    (a, b, c), _ = curve_fit(model, t, y, p0=p0, maxfev=20000)
    return float(a), float(b), float(c)
'''


def check(f):
    import numpy as np
    from scipy.optimize import least_squares

    def sse(p, t, y):
        a, b, c = p
        return float(np.sum((y - a * np.exp(-b * t) - c) ** 2))

    t = np.arange(11.0)
    a, b, c = f(t, 5 * np.exp(-0.7 * t) + 2)
    assert np.allclose([a, b, c], [5, 0.7, 2], atol=1e-5), (a, b, c)
    assert all(isinstance(v, float) for v in (a, b, c))
    rng = np.random.default_rng(129)
    for _ in range(25):
        a0 = float(rng.uniform(0.5, 50))
        b0 = float(10 ** rng.uniform(-2, 1))
        c0 = float(rng.uniform(-20, 20))
        t = rng.uniform(0, rng.uniform(4, 8) / b0, size=int(rng.integers(30, 200)))
        y = a0 * np.exp(-b0 * t) + c0 + rng.normal(scale=0.02 * a0, size=len(t))
        got = f(list(t), list(y))
        best = least_squares(lambda p: y - p[0] * np.exp(-p[1] * t) - p[2], x0=[a0, b0, c0],
                             xtol=1e-14, ftol=1e-14, gtol=1e-14).x
        assert sse(got, t, y) <= sse(best, t, y) * (1 + 1e-4) + 1e-9, (a0, b0, c0, got, best)
        assert np.allclose(got, best, rtol=1e-2, atol=1e-3 * a0), (got, best)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
def _h29_args():
    import math
    t = list(range(11))
    return (t, [5 * math.exp(-0.7 * x) + 2 for x in t])


EXAMPLES = [(_h29_args, (5.0, 0.7, 2.0))]
EXAMPLE_CMP = "approx"  # "up to rounding"

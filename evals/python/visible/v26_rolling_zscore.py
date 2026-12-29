CATEGORY = "data"
LIBS = ["numpy"]
ENTRY = "rolling_zscore"
PROMPT = """Implement `rolling_zscore(x, window: int) -> numpy.ndarray` using numpy, vectorized (no Python
loop over the elements).

`x` is a 1-D sequence of floats (list or numpy array). For each position i >= window-1,
compute the z-score of x[i] with respect to the window x[i-window+1 .. i] (inclusive):
(x[i] - mean) / std, where std is the population standard deviation (ddof=0). If std is 0
(or below 1e-12) the z-score is 0.0. Positions i < window-1 are NaN. Return a float array of
the same length as x. Raise ValueError if window < 1.

Example:
rolling_zscore([1, 2, 3, 4, 10], 3) -> array([nan, nan, 1.2247..., 1.2247..., 1.4018...])
"""
REFERENCE = r'''
import numpy as np

def rolling_zscore(x, window):
    if window < 1:
        raise ValueError("window must be >= 1")
    x = np.asarray(x, dtype=float)
    out = np.full(x.shape, np.nan)
    if len(x) < window:
        return out
    w = np.lib.stride_tricks.sliding_window_view(x, window)
    mean = w.mean(axis=1)
    std = w.std(axis=1)
    z = np.zeros_like(mean)
    ok = std >= 1e-12
    z[ok] = (x[window - 1:][ok] - mean[ok]) / std[ok]
    out[window - 1:] = z
    return out
'''


def check(f):
    import time
    import numpy as np
    r = np.asarray(f([1, 2, 3, 4, 10], 3), dtype=float)
    assert r.shape == (5,) and np.isnan(r[:2]).all()
    assert np.allclose(r[2:], [1.224744871, 1.224744871, 1.401826052])
    assert np.allclose(np.asarray(f([5, 5, 5, 5], 2), dtype=float)[1:], 0.0)
    assert np.isnan(np.asarray(f([1.0, 2.0], 3), dtype=float)).all()
    assert np.allclose(np.asarray(f([3.0, -1.0], 1), dtype=float), 0.0)
    try:
        f([1, 2], 0)
        raise AssertionError("ValueError expected")
    except ValueError:
        pass
    rng = np.random.default_rng(26)
    for _ in range(50):
        x = rng.normal(size=rng.integers(1, 40)) * rng.choice([1, 1000])
        w = int(rng.integers(1, 10))
        exp = np.full(len(x), np.nan)
        for i in range(w - 1, len(x)):
            seg = x[i - w + 1:i + 1]
            s = seg.std()
            exp[i] = 0.0 if s < 1e-12 else (x[i] - seg.mean()) / s
        got = np.asarray(f(list(x), w), dtype=float)
        assert np.allclose(got, exp, equal_nan=True, atol=1e-8), (x, w)
    big = rng.normal(size=2_000_000)
    t0 = time.time()
    f(big, 50)
    assert time.time() - t0 < 6, "too slow: vectorize it"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([1, 2, 3, 4, 10], 3), [float("nan"), float("nan"), 1.2247, 1.2247, 1.4018])]
EXAMPLE_CMP = "approx"  # the prompt shows truncated values (1.2247...)

CATEGORY = "debug"
ENTRY = "moving_average"
PROMPT = """The function below should return the list of averages (as floats) of every full window
of `window` consecutive values, from left to right; that is len(values) - window + 1
averages, or an empty list if there are fewer than `window` values. It must raise
ValueError if window <= 0, and it should run in O(n). It has bugs: fix it and return the
corrected function.

```python
def moving_average(values, window):
    if window <= 0:
        raise ValueError("window must be positive")
    result = []
    total = sum(values[:window])
    for i in range(window, len(values)):
        result.append(total // window)
        total += values[i] - values[i - window]
    return result
```
"""
REFERENCE = r'''
def moving_average(values, window):
    if window <= 0:
        raise ValueError("window must be positive")
    if len(values) < window:
        return []
    total = sum(values[:window])
    result = [total / window]
    for i in range(window, len(values)):
        total += values[i] - values[i - window]
        result.append(total / window)
    return result
'''


def check(f):
    import random

    def close(a, b):
        return len(a) == len(b) and all(abs(x - y) < 1e-9 for x, y in zip(a, b))

    assert close(f([1, 2, 3, 4], 2), [1.5, 2.5, 3.5])
    assert close(f([1, 2, 3], 3), [2.0])
    assert f([1, 2], 3) == []
    assert f([], 1) == []
    assert close(f([5], 1), [5.0])
    for w in (0, -1):
        try:
            f([1, 2], w)
        except ValueError:
            pass
        else:
            raise AssertionError("ValueError expected")
    rng = random.Random(5)
    for _ in range(100):
        v = [rng.randint(-50, 50) for _ in range(rng.randint(0, 20))]
        w = rng.randint(1, 6)
        exp = [sum(v[i:i + w]) / w for i in range(len(v) - w + 1)]
        assert close(f(v, w), exp), (v, w)
    big = list(range(200_000))
    assert len(f(big, 1000)) == 199_001


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = []  # the prompt has no concrete example

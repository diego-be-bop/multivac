CATEGORY = "debug"
ENTRY = "dedupe_keep_last"
PROMPT = """The function below should remove duplicates from `items` keeping only the LAST occurrence
of each element; the result must list those last occurrences in their original relative
order. Elements are hashable. It must run in O(n) for up to 200_000 items. It has bugs:
fix it and return the corrected function.

Example: dedupe_keep_last([1, 2, 1, 3, 2]) -> [1, 3, 2]

```python
def dedupe_keep_last(items):
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
```
"""
REFERENCE = r'''
def dedupe_keep_last(items):
    seen = set()
    result = []
    for item in reversed(items):
        if item not in seen:
            seen.add(item)
            result.append(item)
    result.reverse()
    return result
'''


def check(f):
    import random
    assert f([]) == []
    assert f([1, 2, 1, 3, 2]) == [1, 3, 2]
    assert f(["a", "a", "a"]) == ["a"]
    assert f([1, 2, 3]) == [1, 2, 3]
    assert f((3, 1, 3)) == [1, 3]
    rng = random.Random(29)
    for _ in range(200):
        xs = [rng.randint(0, 6) for _ in range(rng.randint(0, 15))]
        exp = [x for i, x in enumerate(xs) if x not in xs[i + 1:]]
        assert f(xs) == exp, xs
    big = list(range(100_000)) * 2
    assert f(big) == list(range(100_000))


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([1, 2, 1, 3, 2],), [1, 3, 2])]

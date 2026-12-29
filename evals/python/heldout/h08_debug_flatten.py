CATEGORY = "debug"
ENTRY = "flatten"
PROMPT = """The function below should flatten lists and tuples nested at any depth into a single
flat list, keeping the original order. Strings, bytes, dicts, sets and every other object
must be kept as single items (never iterated). The input itself can be a list or a tuple.
It has bugs: fix it and return the corrected function.

```python
def flatten(nested):
    result = []
    for item in nested:
        if isinstance(item, list):
            result.extend(flatten(item))
        elif hasattr(item, "__iter__"):
            result.extend(item)
        else:
            result.append(item)
    return result
```
"""
REFERENCE = r'''
def flatten(nested):
    result = []
    for item in nested:
        if isinstance(item, (list, tuple)):
            result.extend(flatten(item))
        else:
            result.append(item)
    return result
'''


def check(f):
    assert f([]) == []
    assert f([1, [2, [3, [4]]], 5]) == [1, 2, 3, 4, 5]
    assert f((1, (2, [3, (4,)]))) == [1, 2, 3, 4]
    assert f(["ab", ("c", ["d"])]) == ["ab", "c", "d"]
    assert f([b"xy", {"k": 1}, {3}]) == [b"xy", {"k": 1}, {3}]
    assert f([[], (), [[]]]) == []
    assert f([None, 0, "", [False]]) == [None, 0, "", False]
    r = range(3)
    assert f([r]) == [r]


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = []  # the prompt has no concrete example

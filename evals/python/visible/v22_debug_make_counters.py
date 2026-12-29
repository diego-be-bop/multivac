CATEGORY = "debug"
ENTRY = "make_counters"
PROMPT = """`make_counters(names, start=None)` should return a dict that maps each name to an
independent counter function. Calling a counter with no argument increments it by 1, calling
it with an integer n increments it by n; each call returns the counter's new value. Every
counter starts from the value given for its name in `start` (a dict), or 0 if absent.
Calling make_counters again must give brand new counters, and the caller's `start` dict must
not be modified. It has bugs. Fix it and return the corrected function.

```python
def make_counters(names, start={}):
    counters = {}
    for name in names:
        start.setdefault(name, 0)
        def counter(step=1):
            start[name] += step
            return start[name]
        counters[name] = counter
    return counters
```
"""
REFERENCE = r'''
def make_counters(names, start=None):
    start = dict(start or {})
    counters = {}
    for name in names:
        def make(value):
            state = [value]
            def counter(step=1):
                state[0] += step
                return state[0]
            return counter
        counters[name] = make(start.get(name, 0))
    return counters
'''


def check(f):
    c = f(["a", "b"])
    assert c["a"]() == 1
    assert c["a"](5) == 6
    assert c["b"]() == 1, "counters must be independent"
    c2 = f(["a"])
    assert c2["a"]() == 1, "a new call must give fresh counters"
    assert c["a"]() == 7
    st = {"x": 10}
    c3 = f(["x", "y"], st)
    assert c3["x"](2) == 12 and c3["y"]() == 1
    assert st == {"x": 10}, "start must not be modified"
    c4 = f(["x"], st)
    assert c4["x"]() == 11
    assert f([]) == {}


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = []  # the prompt has no concrete example

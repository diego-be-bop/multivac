CATEGORY = "debug"
ENTRY = "insert_interval"
PROMPT = """`insert_interval(intervals, new)` receives a list of closed intervals [a, b] (a <= b),
sorted by start and pairwise disjoint and non-touching, plus a new interval. It should return
a new sorted list where `new` has been inserted and merged with every interval it overlaps or
touches (sharing an endpoint counts as touching: [1, 2] and [2, 5] become [1, 5]; but [1, 2]
and [3, 4] stay separate). The input list must not be modified. It has bugs. Fix it and
return the corrected function.

```python
def insert_interval(intervals, new):
    out = []
    start, end = new
    i = 0
    while i < len(intervals) and intervals[i][1] < start:
        out.append(intervals[i])
        i += 1
    while i < len(intervals) and intervals[i][0] < end:
        start = min(start, intervals[i][0])
        end = max(end, intervals[i][1])
        i += 1
    out.append([start, end])
    out.extend(intervals[i + 1:])
    return out
```
"""
REFERENCE = r'''
def insert_interval(intervals, new):
    out = []
    start, end = new
    i = 0
    while i < len(intervals) and intervals[i][1] < start:
        out.append(list(intervals[i]))
        i += 1
    while i < len(intervals) and intervals[i][0] <= end:
        start = min(start, intervals[i][0])
        end = max(end, intervals[i][1])
        i += 1
    out.append([start, end])
    out.extend(list(x) for x in intervals[i:])
    return out
'''


def check(f):
    import copy
    import random
    assert f([[1, 3], [6, 9]], [2, 5]) == [[1, 5], [6, 9]]
    assert f([[1, 2], [5, 6]], [2, 5]) == [[1, 6]]
    assert f([[1, 2], [5, 6]], [3, 4]) == [[1, 2], [3, 4], [5, 6]]
    assert f([], [4, 8]) == [[4, 8]]
    assert f([[1, 2]], [5, 7]) == [[1, 2], [5, 7]]
    assert f([[5, 7]], [1, 2]) == [[1, 2], [5, 7]]

    def brute(intervals, new):
        cells = set()
        for a, b in intervals + [new]:
            cells.update(range(2 * a, 2 * b + 1))
        out, cur = [], None
        for x in sorted(cells):
            if cur and x == cur[1] + 1:
                cur[1] = x
            else:
                cur = [x, x]
                out.append(cur)
        return [[a // 2, b // 2] for a, b in out]

    rng = random.Random(23)
    for _ in range(400):
        pts = sorted(rng.sample(range(0, 40), 2 * rng.randint(0, 5)))
        intervals = [[pts[i], pts[i + 1]] for i in range(0, len(pts), 2)]
        intervals = [iv for k, iv in enumerate(intervals) if k == 0 or iv[0] > intervals[k - 1][1] + 0]
        a = rng.randint(-2, 41)
        new = [a, a + rng.randint(0, 8)]
        snapshot = copy.deepcopy(intervals)
        got = f(intervals, list(new))
        assert intervals == snapshot, "input modified"
        assert got == brute(snapshot, new), (snapshot, new, got)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    # "[1, 2] and [2, 5] become [1, 5]; but [1, 2] and [3, 4] stay separate"
    (([[1, 2]], [2, 5]), [[1, 5]]),
    (([[1, 2]], [3, 4]), [[1, 2], [3, 4]]),
]

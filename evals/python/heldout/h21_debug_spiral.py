CATEGORY = "debug"
ENTRY = "spiral_order"
PROMPT = """`spiral_order(matrix)` should return the elements of a rectangular matrix (list of rows,
possibly empty, rows possibly empty) in clockwise spiral order starting from the top-left
corner, each element exactly once. It has bugs. Fix it and return the corrected function.

```python
def spiral_order(matrix):
    out = []
    top, bottom = 0, len(matrix)
    left, right = 0, len(matrix[0])
    while top < bottom and left < right:
        for c in range(left, right):
            out.append(matrix[top][c])
        top += 1
        for r in range(top, bottom):
            out.append(matrix[r][right - 1])
        right -= 1
        for c in range(right - 1, left - 1, -1):
            out.append(matrix[bottom - 1][c])
        bottom -= 1
        for r in range(bottom - 1, top - 1, -1):
            out.append(matrix[r][left])
        left += 1
    return out
```
"""
REFERENCE = r'''
def spiral_order(matrix):
    if not matrix or not matrix[0]:
        return []
    out = []
    top, bottom = 0, len(matrix)
    left, right = 0, len(matrix[0])
    while top < bottom and left < right:
        for c in range(left, right):
            out.append(matrix[top][c])
        top += 1
        for r in range(top, bottom):
            out.append(matrix[r][right - 1])
        right -= 1
        if top < bottom:
            for c in range(right - 1, left - 1, -1):
                out.append(matrix[bottom - 1][c])
            bottom -= 1
        if left < right:
            for r in range(bottom - 1, top - 1, -1):
                out.append(matrix[r][left])
            left += 1
    return out
'''


def check(f):
    import random
    assert f([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [1, 2, 3, 6, 9, 8, 7, 4, 5]
    assert f([]) == []
    assert f([[]]) == []
    assert f([[1, 2, 3]]) == [1, 2, 3]
    assert f([[1], [2], [3]]) == [1, 2, 3]
    assert f([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]

    def brute(m):
        m = [row[:] for row in m]
        out = []
        while m and m[0]:
            out += m.pop(0)
            m = [list(r) for r in zip(*m)][::-1]
        return out

    rng = random.Random(121)
    for _ in range(200):
        R, C = rng.randint(1, 6), rng.randint(1, 6)
        m = [[rng.randint(0, 99) for _ in range(C)] for _ in range(R)]
        assert f([row[:] for row in m]) == brute(m), m


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = []  # the prompt has no concrete example

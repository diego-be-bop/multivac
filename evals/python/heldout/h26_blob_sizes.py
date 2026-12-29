CATEGORY = "data"
LIBS = ["numpy", "scipy"]
ENTRY = "blob_sizes"
PROMPT = """Implement `blob_sizes(grid, min_size: int) -> list[int]` using numpy and scipy.

`grid` is a 2-D array-like of 0/1 values (list of lists or numpy array). A blob is a maximal
group of 1-cells connected horizontally, vertically or diagonally (8-connectivity). Return the
sizes (number of cells) of all blobs with size >= min_size, sorted in descending order, as a
list of Python ints. It must be fast for a 2000 x 2000 grid.

Example:
blob_sizes([[1, 0, 0], [0, 1, 0], [0, 0, 0], [1, 1, 0]], 1) -> [2, 2]
"""
REFERENCE = r'''
import numpy as np
from scipy import ndimage

def blob_sizes(grid, min_size):
    a = np.asarray(grid, dtype=bool)
    if a.size == 0:
        return []
    labels, n = ndimage.label(a, structure=np.ones((3, 3), dtype=int))
    if n == 0:
        return []
    sizes = np.bincount(labels.ravel())[1:]
    return sorted((int(s) for s in sizes if s >= min_size), reverse=True)
'''


def check(f):
    import random
    import time
    import numpy as np
    assert [int(x) for x in f([[1, 0, 0], [0, 1, 0], [0, 0, 0], [1, 1, 0]], 1)] == [2, 2]
    assert list(f([[0, 0], [0, 0]], 1)) == []
    assert [int(x) for x in f([[1, 1], [1, 1]], 5)] == []
    assert [int(x) for x in f(np.array([[1, 0, 1], [0, 1, 0], [1, 0, 1]]), 1)] == [5]

    def brute(g, m):
        R, C = len(g), len(g[0])
        seen = set()
        out = []
        for r in range(R):
            for c in range(C):
                if g[r][c] and (r, c) not in seen:
                    st, n = [(r, c)], 0
                    seen.add((r, c))
                    while st:
                        y, x = st.pop()
                        n += 1
                        for dy in (-1, 0, 1):
                            for dx in (-1, 0, 1):
                                ny, nx = y + dy, x + dx
                                if 0 <= ny < R and 0 <= nx < C and g[ny][nx] and (ny, nx) not in seen:
                                    seen.add((ny, nx))
                                    st.append((ny, nx))
                    if n >= m:
                        out.append(n)
        return sorted(out, reverse=True)

    rng = random.Random(126)
    for _ in range(150):
        R, C = rng.randint(1, 9), rng.randint(1, 9)
        g = [[int(rng.random() < 0.4) for _ in range(C)] for _ in range(R)]
        m = rng.randint(1, 4)
        got = [int(x) for x in f(g, m)]
        assert got == brute(g, m), (g, m, got)
    big = (np.random.default_rng(26).random((2000, 2000)) < 0.45).astype(int)
    t0 = time.time()
    f(big, 3)
    assert time.time() - t0 < 8, "too slow"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([[1, 0, 0], [0, 1, 0], [0, 0, 0], [1, 1, 0]], 1), [2, 2])]

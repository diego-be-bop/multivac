CATEGORY = "algo"
ENTRY = "shortest_with_breaks"
PROMPT = """Implement `shortest_with_breaks(grid: list[str], k: int) -> int`.

`grid` is a rectangle of characters: "." is free, "#" is a wall. You start at the top-left
cell and want to reach the bottom-right cell moving up/down/left/right one cell per step. You
may walk through at most k wall cells in total (each wall cell entered counts once per
entry). Return the minimum number of steps, or -1 if impossible. The start and target cells
may themselves be walls: the start does not count against k, the target does if it is a wall.
A 1x1 grid needs 0 steps.

Example:
shortest_with_breaks(["..#", "##.", "..."], 1) -> 4
"""
REFERENCE = r'''
from collections import deque

def shortest_with_breaks(grid, k):
    R, C = len(grid), len(grid[0])
    if R == 1 and C == 1:
        return 0
    seen = {(0, 0, k)}
    q = deque([(0, 0, k, 0)])
    while q:
        r, c, left, d = q.popleft()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < R and 0 <= nc < C:
                nl = left - (grid[nr][nc] == "#")
                if nl < 0:
                    continue
                if (nr, nc) == (R - 1, C - 1):
                    return d + 1
                if (nr, nc, nl) not in seen:
                    seen.add((nr, nc, nl))
                    q.append((nr, nc, nl, d + 1))
    return -1
'''


def check(f):
    import heapq
    import random
    assert f(["..#", "##.", "..."], 1) == 4
    assert f(["."], 0) == 0
    assert f(["#"], 0) == 0
    assert f([".#", "#."], 0) == -1
    assert f([".#", "#."], 1) == 2
    assert f(["..#"], 0) == -1
    assert f(["..#"], 1) == 2

    def brute(grid, k):
        R, C = len(grid), len(grid[0])
        best = {}
        pq = [(0, 0, 0, 0)]
        while pq:
            d, used, r, c = heapq.heappop(pq)
            if (r, c) == (R - 1, C - 1):
                return d
            if any(best.get((r, c, u), 10 ** 9) <= d for u in range(used + 1)):
                continue
            best[(r, c, used)] = d
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nr, nc = r + dr, c + dc
                if 0 <= nr < R and 0 <= nc < C:
                    nu = used + (grid[nr][nc] == "#")
                    if nu <= k:
                        heapq.heappush(pq, (d + 1, nu, nr, nc))
        return -1

    rng = random.Random(113)
    for _ in range(300):
        R, C = rng.randint(1, 5), rng.randint(1, 5)
        grid = ["".join(rng.choice(".#.") for _ in range(C)) for _ in range(R)]
        k = rng.randint(0, 3)
        assert f(list(grid), k) == brute(grid, k), (grid, k)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [((["..#", "##.", "..."], 1), 4)]

CATEGORY = "algo"
ENTRY = "cheapest_within_stops"
PROMPT = """Implement `cheapest_within_stops(n: int, flights: list[tuple[int, int, int]], src: int, dst: int, k: int) -> int`.

There are n cities numbered 0..n-1. Each flight (u, v, price) goes from u to v (one way)
with a non-negative price. Return the cheapest total price to travel from src to dst using
at most k intermediate stops (that is, at most k+1 flights), or -1 if it is impossible.
If src == dst the answer is 0. There may be several flights between the same two cities.

Example:
cheapest_within_stops(4, [(0,1,100),(1,2,100),(2,0,100),(1,3,600),(2,3,200)], 0, 3, 1) -> 700
"""
REFERENCE = r'''
def cheapest_within_stops(n, flights, src, dst, k):
    INF = float("inf")
    dist = [INF] * n
    dist[src] = 0
    for _ in range(k + 1):
        new = dist[:]
        for u, v, p in flights:
            if dist[u] + p < new[v]:
                new[v] = dist[u] + p
        dist = new
    return -1 if dist[dst] == INF else dist[dst]
'''


def check(f):
    import itertools
    import random
    assert f(4, [(0, 1, 100), (1, 2, 100), (2, 0, 100), (1, 3, 600), (2, 3, 200)], 0, 3, 1) == 700
    assert f(3, [(0, 1, 100), (1, 2, 100), (0, 2, 500)], 0, 2, 1) == 200
    assert f(3, [(0, 1, 100), (1, 2, 100), (0, 2, 500)], 0, 2, 0) == 500
    assert f(3, [(0, 1, 5)], 0, 2, 3) == -1
    assert f(2, [], 1, 1, 0) == 0

    def brute(n, flights, src, dst, k):
        best = -1
        adj = {}
        for u, v, p in flights:
            adj.setdefault(u, []).append((v, p))
        stack = [(src, 0, 0)]
        while stack:
            node, cost, used = stack.pop()
            if node == dst and (best == -1 or cost < best):
                best = cost
            if used == k + 1:
                continue
            for v, p in adj.get(node, []):
                stack.append((v, cost + p, used + 1))
        return best

    rng = random.Random(13)
    for _ in range(300):
        n = rng.randint(1, 6)
        flights = [(rng.randrange(n), rng.randrange(n), rng.randint(0, 20)) for _ in range(rng.randint(0, 10))]
        src, dst, k = rng.randrange(n), rng.randrange(n), rng.randint(0, 3)
        assert f(n, list(flights), src, dst, k) == brute(n, flights, src, dst, k), (n, flights, src, dst, k)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    ((4, [(0, 1, 100), (1, 2, 100), (2, 0, 100), (1, 3, 600), (2, 3, 200)], 0, 3, 1), 700),
]

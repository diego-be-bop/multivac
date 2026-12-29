CATEGORY = "algo"
ENTRY = "lru_simulate"
PROMPT = """Implement `lru_simulate(capacity: int, ops: list[tuple]) -> list[int]`.

Simulate a least-recently-used cache with the given capacity (>= 1). Each operation is
either ("put", key, value) or ("get", key). A get returns the stored value (or -1 if the
key is absent) and marks the key as most recently used. A put inserts or updates the key
and marks it as most recently used; if the cache then holds more than `capacity` keys, the
least recently used key is evicted. Return the list of results of the get operations, in
order. Every operation must be O(1) on average (up to 200_000 operations).

Example:
lru_simulate(2, [("put", 1, 1), ("put", 2, 2), ("get", 1), ("put", 3, 3), ("get", 2)])
-> [1, -1]
"""
REFERENCE = r'''
from collections import OrderedDict

def lru_simulate(capacity, ops):
    cache = OrderedDict()
    out = []
    for op in ops:
        if op[0] == "get":
            k = op[1]
            if k in cache:
                cache.move_to_end(k)
                out.append(cache[k])
            else:
                out.append(-1)
        else:
            _, k, v = op
            cache[k] = v
            cache.move_to_end(k)
            if len(cache) > capacity:
                cache.popitem(last=False)
    return out
'''


def check(f):
    import random
    exec(REFERENCE, ns := {})
    ref = ns["lru_simulate"]
    assert f(2, [("put", 1, 1), ("put", 2, 2), ("get", 1), ("put", 3, 3), ("get", 2)]) == [1, -1]
    assert f(1, [("get", 1)]) == [-1]
    assert f(2, [("put", 1, 1), ("put", 2, 2), ("put", 1, 10), ("put", 3, 3),
                 ("get", 1), ("get", 2), ("get", 3)]) == [10, -1, 3]
    rng = random.Random(23)
    for _ in range(200):
        cap = rng.randint(1, 4)
        ops = [("get", rng.randint(0, 6)) if rng.random() < 0.5 else
               ("put", rng.randint(0, 6), rng.randint(0, 99)) for _ in range(rng.randint(0, 30))]
        assert f(cap, ops) == ref(cap, ops), (cap, ops)
    ops = [("put", i % 5000, i) if i % 3 else ("get", (i * 7) % 6000) for i in range(200_000)]
    assert f(1000, ops) == ref(1000, ops)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [((2, [("put", 1, 1), ("put", 2, 2), ("get", 1), ("put", 3, 3), ("get", 2)]), [1, -1])]

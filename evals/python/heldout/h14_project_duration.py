CATEGORY = "algo"
ENTRY = "project_duration"
PROMPT = """Implement `project_duration(durations: dict[str, int], deps: list[tuple[str, str]]) -> tuple[int, list[str]]`.

A project is made of tasks; durations[t] >= 0 is the time task t takes. Each pair (a, b) in
`deps` means b can start only after a has finished. Any number of tasks can run in parallel.
Return (total, critical) where total is the minimum time to finish all tasks and critical is
a critical chain: a chain of tasks in execution order that starts at a task with no
prerequisites, follows dependencies, ends at a task that nothing depends on, and whose
durations sum to total. If several such chains exist, return the lexicographically smallest
list of names. Raise ValueError if
the dependencies contain a cycle or an unknown task. No tasks -> (0, []).

Example:
project_duration({"a": 3, "b": 2, "c": 4, "d": 1}, [("a", "c"), ("b", "c"), ("c", "d")])
-> (8, ["a", "c", "d"])
"""
REFERENCE = r'''
from functools import lru_cache

def project_duration(durations, deps):
    succ = {t: set() for t in durations}
    pred = {t: set() for t in durations}
    for a, b in deps:
        if a not in durations or b not in durations:
            raise ValueError("unknown task")
        succ[a].add(b)
        pred[b].add(a)
    indeg = {t: len(pred[t]) for t in durations}
    order, stack = [], [t for t in durations if indeg[t] == 0]
    while stack:
        t = stack.pop()
        order.append(t)
        for b in succ[t]:
            indeg[b] -= 1
            if indeg[b] == 0:
                stack.append(b)
    if len(order) != len(durations):
        raise ValueError("cycle")
    best = {}
    for t in reversed(order):
        tail = [(best[s][0], best[s][1]) for s in succ[t]]
        if tail:
            length, chain = min(tail, key=lambda x: (-x[0], x[1]))
        else:
            length, chain = 0, []
        best[t] = (durations[t] + length, [t] + chain)
    if not best:
        return 0, []
    total, chain = min((best[t] for t in durations if not pred[t]), key=lambda x: (-x[0], x[1]))
    return total, chain
'''


def check(f):
    import itertools
    import random
    r = f({"a": 3, "b": 2, "c": 4, "d": 1}, [("a", "c"), ("b", "c"), ("c", "d")])
    assert tuple(r) == (8, ["a", "c", "d"]), r
    assert tuple(f({}, [])) == (0, [])
    assert tuple(f({"x": 0, "y": 0}, [])) == (0, ["x"])
    assert tuple(f({"b": 5, "a": 5}, [])) == (5, ["a"])
    for deps in ([("a", "b"), ("b", "a")], [("a", "q")], [("a", "a")]):
        try:
            f({"a": 1, "b": 1}, deps)
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {deps}")

    def brute(dur, deps):
        names = list(dur)
        succ = {t: {b for a, b in deps if a == t} for t in names}
        has_pred = {b for a, b in deps}
        chains = []

        def walk(path):
            if not succ[path[-1]]:
                chains.append(path)
            for s in succ[path[-1]]:
                walk(path + [s])

        for t in names:
            if t not in has_pred:
                walk([t])
        if not chains:
            return 0, []
        return min(((sum(dur[x] for x in c), c) for c in chains), key=lambda x: (-x[0], x[1]))

    rng = random.Random(114)
    for _ in range(250):
        names = rng.sample("abcdefg", rng.randint(1, 6))
        dur = {t: rng.randint(0, 5) for t in names}
        order = names[:]
        rng.shuffle(order)
        deps = []
        for _ in range(rng.randint(0, 7)):
            i, j = sorted(rng.sample(range(len(order)), 2)) if len(order) > 1 else (0, 0)
            if i != j:
                deps.append((order[i], order[j]))
        total, chain = f(dict(dur), list(deps))
        assert (total, list(chain)) == brute(dur, deps), (dur, deps, total, chain)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (({"a": 3, "b": 2, "c": 4, "d": 1}, [("a", "c"), ("b", "c"), ("c", "d")]), (8, ["a", "c", "d"])),
]

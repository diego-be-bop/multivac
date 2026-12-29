CATEGORY = "algo"
ENTRY = "lexi_topo_order"
PROMPT = """Implement `lexi_topo_order(tasks: list[str], deps: list[tuple[str, str]]) -> list[str]`.

`tasks` lists distinct task names. Each pair (a, b) in `deps` means "a must come before b".
Return an ordering of all tasks that respects every dependency; among all valid orderings
return the lexicographically smallest one (compare the lists element by element, using normal
string comparison). Raise ValueError if the dependencies contain a cycle or mention a task
that is not in `tasks`. Duplicate pairs may appear and are harmless.

Example:
lexi_topo_order(["c", "a", "b", "d"], [("c", "a"), ("b", "a")]) -> ["b", "c", "a", "d"]
"""
REFERENCE = r'''
import heapq

def lexi_topo_order(tasks, deps):
    names = set(tasks)
    indeg = {t: 0 for t in tasks}
    out = {t: set() for t in tasks}
    for a, b in deps:
        if a not in names or b not in names:
            raise ValueError("unknown task")
        if b not in out[a]:
            out[a].add(b)
            indeg[b] += 1
    heap = [t for t in tasks if indeg[t] == 0]
    heapq.heapify(heap)
    order = []
    while heap:
        t = heapq.heappop(heap)
        order.append(t)
        for b in out[t]:
            indeg[b] -= 1
            if indeg[b] == 0:
                heapq.heappush(heap, b)
    if len(order) != len(tasks):
        raise ValueError("cycle")
    return order
'''


def check(f):
    import itertools
    import random
    assert f(["c", "a", "b", "d"], [("c", "a"), ("b", "a")]) == ["b", "c", "a", "d"]
    assert f([], []) == []
    for bad in ([("a", "b"), ("b", "a")], [("a", "z")], [("a", "a")]):
        try:
            f(["a", "b"], bad)
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {bad}")
    rng = random.Random(14)
    letters = "abcdef"
    for _ in range(200):
        tasks = rng.sample(letters, rng.randint(1, 6))
        deps = [tuple(rng.sample(tasks, 2)) for _ in range(rng.randint(0, 6)) if len(tasks) > 1]
        valid = [list(p) for p in itertools.permutations(tasks)
                 if all(p.index(a) < p.index(b) for a, b in deps)]
        if valid:
            assert f(list(tasks), list(deps)) == min(valid), (tasks, deps)
        else:
            try:
                f(list(tasks), list(deps))
            except ValueError:
                continue
            raise AssertionError(f"ValueError expected for {tasks} {deps}")


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [((["c", "a", "b", "d"], [("c", "a"), ("b", "a")]), ["b", "c", "a", "d"])]

CATEGORY = "algo"
ENTRY = "schedule_tasks"
PROMPT = """Implement `schedule_tasks(durations: dict[str, int], deps: dict[str, list[str]]) -> int`.

`durations` maps each task name to its duration (a non-negative integer).
`deps[t]` lists the tasks that must be finished before task `t` can start; a task that is
missing from `deps` has no prerequisites. There are unlimited workers, so independent
tasks run in parallel. Return the minimum total time to finish all tasks (0 if there are
no tasks).
Raise ValueError if the dependencies contain a cycle, or if `deps` mentions a task (as key
or as prerequisite) that is not in `durations`.

Example: schedule_tasks({"a": 3, "b": 2, "c": 4}, {"c": ["a", "b"]}) -> 7
"""
REFERENCE = r'''
from collections import deque

def schedule_tasks(durations, deps):
    for t, pre in deps.items():
        if t not in durations or any(p not in durations for p in pre):
            raise ValueError("unknown task")
    indeg = {t: 0 for t in durations}
    nxt = {t: [] for t in durations}
    for t, pre in deps.items():
        for p in pre:
            indeg[t] += 1
            nxt[p].append(t)
    start = {t: 0 for t in durations}
    q = deque(t for t, d in indeg.items() if d == 0)
    done = 0
    end = 0
    while q:
        t = q.popleft()
        done += 1
        fin = start[t] + durations[t]
        end = max(end, fin)
        for u in nxt[t]:
            start[u] = max(start[u], fin)
            indeg[u] -= 1
            if indeg[u] == 0:
                q.append(u)
    if done != len(durations):
        raise ValueError("cycle")
    return end
'''


def check(f):
    def raises(*args):
        try:
            f(*args)
        except ValueError:
            return True
        return False

    assert f({}, {}) == 0
    assert f({"a": 3}, {}) == 3
    assert f({"a": 3, "b": 2, "c": 4}, {"c": ["a", "b"]}) == 7
    assert f({"a": 1, "b": 2, "c": 3}, {"b": ["a"], "c": ["b"]}) == 6
    assert f({"a": 5, "b": 1, "c": 1, "d": 1}, {"d": ["b", "c"], "c": ["b"]}) == 5
    assert f({"a": 2, "b": 0, "c": 3}, {"b": ["a"], "c": ["b"]}) == 5
    assert raises({"a": 1, "b": 1}, {"a": ["b"], "b": ["a"]})
    assert raises({"a": 1}, {"a": ["a"]})
    assert raises({"a": 1}, {"a": ["zzz"]})
    assert raises({"a": 1}, {"zzz": ["a"]})
    n = 5000
    chain = {f"t{i}": 1 for i in range(n)}
    deps = {f"t{i}": [f"t{i-1}"] for i in range(1, n)}
    assert f(chain, deps) == n


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(({"a": 3, "b": 2, "c": 4}, {"c": ["a", "b"]}), 7)]

CATEGORY = "algo"
ENTRY = "max_profit_jobs"
PROMPT = """Implement `max_profit_jobs(jobs: list[tuple[int, int, int]]) -> int`.

Each job is (start, end, profit) with start < end and profit >= 0; it occupies the
half-open time interval [start, end), so a job ending at time t is compatible with a job
starting at time t. Choose a set of pairwise non-overlapping jobs with maximum total profit
and return that total. The list may be empty (answer 0) and is not sorted.
It must run fast for 50 000 jobs.

Example:
max_profit_jobs([(1, 3, 50), (2, 4, 10), (3, 5, 40), (3, 6, 70)]) -> 120
"""
REFERENCE = r'''
import bisect

def max_profit_jobs(jobs):
    jobs = sorted(jobs, key=lambda j: j[1])
    ends = [j[1] for j in jobs]
    best = [0] * (len(jobs) + 1)
    for i, (s, e, p) in enumerate(jobs):
        k = bisect.bisect_right(ends, s, 0, i)
        best[i + 1] = max(best[i], best[k] + p)
    return best[-1]
'''


def check(f):
    import itertools
    import random
    import time
    assert f([(1, 3, 50), (2, 4, 10), (3, 5, 40), (3, 6, 70)]) == 120
    assert f([]) == 0
    assert f([(1, 2, 5), (2, 3, 5), (3, 4, 5)]) == 15
    assert f([(1, 10, 100), (1, 2, 30), (2, 3, 30), (3, 10, 30)]) == 100

    def brute(jobs):
        best = 0
        for r in range(len(jobs) + 1):
            for combo in itertools.combinations(jobs, r):
                c = sorted(combo)
                if all(c[i][1] <= c[i + 1][0] for i in range(len(c) - 1)):
                    best = max(best, sum(j[2] for j in c))
        return best

    rng = random.Random(15)
    for _ in range(200):
        jobs = []
        for _ in range(rng.randint(0, 8)):
            s = rng.randint(0, 10)
            jobs.append((s, s + rng.randint(1, 5), rng.randint(0, 30)))
        assert f(list(jobs)) == brute(jobs), jobs
    big = []
    for _ in range(50000):
        s = rng.randint(0, 10 ** 6)
        big.append((s, s + rng.randint(1, 1000), rng.randint(0, 100)))
    t0 = time.time()
    f(big)
    assert time.time() - t0 < 5, "too slow"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([(1, 3, 50), (2, 4, 10), (3, 5, 40), (3, 6, 70)],), 120)]

CATEGORY = "algo"
ENTRY = "busiest_room"
PROMPT = """Implement `busiest_room(n: int, meetings: list[tuple[int, int]]) -> int`.

There are n rooms numbered 0..n-1. Each meeting (start, end) has a distinct start time and
start < end; it occupies [start, end). Meetings are processed in order of start time
(the list is not sorted):
- a meeting takes the free room with the lowest number;
- if no room is free, it waits until the earliest moment a room becomes free and keeps its
  original duration; if several rooms free up at that same moment it takes the lowest-numbered
  one. Delayed meetings are served in order of their original start time.
Return the number of the room that held the most meetings (lowest number on ties).
It must be fast for 100 000 meetings.

Example:
busiest_room(2, [(0, 10), (1, 5), (2, 7), (3, 4)]) -> 0
"""
REFERENCE = r'''
import heapq

def busiest_room(n, meetings):
    free = list(range(n))
    busy = []  # (end_time, room)
    count = [0] * n
    for s, e in sorted(meetings):
        while busy and busy[0][0] <= s:
            _, r = heapq.heappop(busy)
            heapq.heappush(free, r)
        if free:
            r = heapq.heappop(free)
            heapq.heappush(busy, (e, r))
        else:
            t, r = heapq.heappop(busy)
            heapq.heappush(busy, (t + e - s, r))
        count[r] += 1
    return max(range(n), key=lambda r: (count[r], -r))
'''


def check(f):
    import random
    import time
    assert f(2, [(0, 10), (1, 5), (2, 7), (3, 4)]) == 0
    assert f(3, [(1, 20), (2, 10), (3, 5), (4, 9), (6, 8)]) == 1
    assert f(1, []) == 0
    assert f(4, [(5, 6)]) == 0

    def brute(n, meetings):
        free_at = [0] * n
        count = [0] * n
        for s, e in sorted(meetings):
            avail = [r for r in range(n) if free_at[r] <= s]
            if avail:
                r = avail[0]
                free_at[r] = e
            else:
                t = min(free_at)
                r = free_at.index(t)
                free_at[r] = t + (e - s)
            count[r] += 1
        return max(range(n), key=lambda r: (count[r], -r))

    rng = random.Random(117)
    for _ in range(400):
        n = rng.randint(1, 4)
        starts = rng.sample(range(0, 30), rng.randint(0, 10))
        meetings = [(s, s + rng.randint(1, 12)) for s in starts]
        assert f(n, list(meetings)) == brute(n, meetings), (n, meetings)
    starts = rng.sample(range(10 ** 7), 100000)
    big = [(s, s + rng.randint(1, 5000)) for s in starts]
    t0 = time.time()
    f(50, big)
    assert time.time() - t0 < 6, "too slow"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [((2, [(0, 10), (1, 5), (2, 7), (3, 4)]), 0)]

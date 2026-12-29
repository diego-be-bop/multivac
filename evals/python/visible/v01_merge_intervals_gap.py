CATEGORY = "algo"
ENTRY = "merge_intervals_gap"
PROMPT = """Implement `merge_intervals_gap(intervals: list[tuple[int, int]], gap: int) -> list[tuple[int, int]]`.

Each interval (start, end) is inclusive with start <= end; the input is not sorted.
Two intervals must be merged when they overlap OR when the distance between the end of one
and the start of the next is at most `gap` (that is, next_start - current_end <= gap).
Merging is transitive. Return the merged intervals as tuples, sorted by start.

Examples:
merge_intervals_gap([(1, 3), (5, 8)], 2) -> [(1, 8)]
merge_intervals_gap([(1, 3), (6, 8)], 2) -> [(1, 3), (6, 8)]
"""
REFERENCE = r'''
def merge_intervals_gap(intervals, gap):
    out = []
    for s, e in sorted(intervals):
        if out and s - out[-1][1] <= gap:
            out[-1] = (out[-1][0], max(out[-1][1], e))
        else:
            out.append((s, e))
    return out
'''


def check(f):
    n = lambda r: [tuple(x) for x in r]
    assert n(f([], 2)) == []
    assert n(f([(5, 5)], 0)) == [(5, 5)]
    assert n(f([(1, 3), (6, 8)], 2)) == [(1, 3), (6, 8)]
    assert n(f([(1, 3), (5, 8)], 2)) == [(1, 8)]
    assert n(f([(10, 12), (1, 4), (2, 3)], 0)) == [(1, 4), (10, 12)]
    assert n(f([(1, 10), (2, 3), (12, 15)], 1)) == [(1, 10), (12, 15)]
    assert n(f([(1, 10), (2, 3), (11, 15)], 1)) == [(1, 15)]
    assert n(f([(1, 2), (4, 5), (7, 8)], 2)) == [(1, 8)]
    assert n(f([(-5, -3), (-1, 0)], 1)) == [(-5, -3), (-1, 0)]


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (([(1, 3), (5, 8)], 2), [(1, 8)]),
    (([(1, 3), (6, 8)], 2), [(1, 3), (6, 8)]),
]

CATEGORY = "algo"
ENTRY = "min_jumps"
PROMPT = """Implement `min_jumps(nums: list[int]) -> int`.

`nums` is a non-empty list of non-negative integers. You start at index 0. From index i
you may jump to i + nums[i] or to i - nums[i], as long as the destination is inside the
list. Return the minimum number of jumps needed to reach the last index, or -1 if it is
unreachable. The list can have up to 100_000 elements.

Examples:
min_jumps([2, 4, 1, 0, 0, 0]) -> 3     (0 -> 2 -> 1 -> 5)
min_jumps([1, 0, 5]) -> -1
"""
REFERENCE = r'''
from collections import deque

def min_jumps(nums):
    n = len(nums)
    dist = [-1] * n
    dist[0] = 0
    q = deque([0])
    while q:
        i = q.popleft()
        if i == n - 1:
            return dist[i]
        for j in (i + nums[i], i - nums[i]):
            if 0 <= j < n and dist[j] == -1:
                dist[j] = dist[i] + 1
                q.append(j)
    return -1
'''


def check(f):
    assert f([0]) == 0
    assert f([5]) == 0
    assert f([1, 1, 1]) == 2
    assert f([2, 0, 0]) == 1
    assert f([1, 0, 5]) == -1
    assert f([2, 4, 1, 0, 0, 0]) == 3
    assert f([2, 3, 1, 1, 4]) == 3
    assert f([4, 0, 0, 0, 2, 0, 0, 9]) == -1
    assert f([3, 0, 2, 0, 0, 0]) == -1
    assert f([1] * 100_000) == 99_999


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([2, 4, 1, 0, 0, 0],), 3), (([1, 0, 5],), -1)]

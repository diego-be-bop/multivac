CATEGORY = "debug"
ENTRY = "max_subarray"
PROMPT = """`max_subarray(nums)` should return (best, start, end) for a non-empty list of integers:
best is the maximum sum of a contiguous non-empty subarray nums[start..end] (inclusive). Among
subarrays with the maximum sum it must return the one with the smallest start, and among those
the smallest end. It must stay O(n). For an empty list it raises ValueError. It has bugs. Fix
it and return the corrected function.

```python
def max_subarray(nums):
    best, cur = 0, 0
    start = best_start = best_end = 0
    for i, x in enumerate(nums):
        if cur <= 0:
            cur = x
            start = i
        else:
            cur += x
        if cur >= best:
            best = cur
            best_start, best_end = start, i
    return best, best_start, best_end
```
"""
REFERENCE = r'''
def max_subarray(nums):
    if not nums:
        raise ValueError("empty")
    best = None
    cur = 0
    start = best_start = best_end = 0
    for i, x in enumerate(nums):
        if i == 0 or cur < 0:
            cur = x
            start = i
        else:
            cur += x
        if best is None or cur > best:
            best = cur
            best_start, best_end = start, i
    return best, best_start, best_end
'''


def check(f):
    import random
    import time
    assert tuple(f([-2, 1, -3, 4, -1, 2, 1, -5, 4])) == (6, 3, 6)
    assert tuple(f([-3, -1, -2])) == (-1, 1, 1)
    assert tuple(f([0, 0, 1])) == (1, 0, 2)
    assert tuple(f([1, -1, 1])) == (1, 0, 0)
    assert tuple(f([0])) == (0, 0, 0)
    try:
        f([])
        raise AssertionError("ValueError expected")
    except ValueError:
        pass

    def brute(nums):
        best = None
        for i in range(len(nums)):
            for j in range(i, len(nums)):
                s = sum(nums[i:j + 1])
                if best is None or s > best[0]:
                    best = (s, i, j)
        return best

    rng = random.Random(122)
    for _ in range(500):
        nums = [rng.randint(-4, 4) for _ in range(rng.randint(1, 10))]
        assert tuple(f(list(nums))) == brute(nums), nums
    big = [rng.randint(-100, 100) for _ in range(300000)]
    t0 = time.time()
    f(big)
    assert time.time() - t0 < 3, "must stay O(n)"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = []  # the prompt has no concrete example

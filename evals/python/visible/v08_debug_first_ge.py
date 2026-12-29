CATEGORY = "debug"
ENTRY = "first_ge"
PROMPT = """The function below should return the index of the first element of the sorted list
`nums` that is greater than or equal to `target`, or len(nums) if there is none
(the same result as bisect.bisect_left). It has bugs. Fix it and return the corrected
function. Do not use the bisect module; keep it a binary search (O(log n)).

```python
def first_ge(nums, target):
    lo, hi = 0, len(nums) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] <= target:
            lo = mid + 1
        else:
            hi = mid
    return lo
```
"""
REFERENCE = r'''
def first_ge(nums, target):
    lo, hi = 0, len(nums)
    while lo < hi:
        mid = (lo + hi) // 2
        if nums[mid] < target:
            lo = mid + 1
        else:
            hi = mid
    return lo
'''


def check(f):
    import bisect
    import random
    assert f([], 5) == 0
    assert f([1, 2, 3], 4) == 3
    assert f([1, 2, 2, 2, 3], 2) == 1
    assert f([5], 5) == 0
    assert f([5], 6) == 1
    rng = random.Random(3)
    for _ in range(500):
        nums = sorted(rng.randint(0, 15) for _ in range(rng.randint(0, 12)))
        t = rng.randint(-2, 17)
        assert f(nums, t) == bisect.bisect_left(nums, t), (nums, t)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = []  # the prompt has no concrete example

CATEGORY = "debug"
ENTRY = "kth_smallest"
PROMPT = """`kth_smallest(nums, k)` should return the k-th smallest element (k is 1-based) of a list
using quickselect, in average O(n) time, without modifying the caller's list and without
sorting the whole list (no sorted(), no list.sort(), no heapq). It must also stay fast when
the list contains many equal values (e.g. 200 000 copies of the same number). It raises
ValueError if k is out of range. It has bugs. Fix it and return the corrected function.

```python
import random

def kth_smallest(nums, k):
    lo, hi = 0, len(nums) - 1
    while True:
        p = nums[random.randint(lo, hi)]
        i = lo
        for j in range(lo, hi + 1):
            if nums[j] < p:
                nums[i], nums[j] = nums[j], nums[i]
                i += 1
        if k == i:
            return p
        elif k < i:
            hi = i - 1
        else:
            lo = i + 1
```
"""
REFERENCE = r'''
import random

def kth_smallest(nums, k):
    if not 1 <= k <= len(nums):
        raise ValueError("k out of range")
    arr = list(nums)
    k -= 1
    while True:
        p = arr[random.randrange(len(arr))]
        less = [x for x in arr if x < p]
        equal = sum(1 for x in arr if x == p)
        if k < len(less):
            arr = less
        elif k < len(less) + equal:
            return p
        else:
            k -= len(less) + equal
            arr = [x for x in arr if x > p]
'''


def check(f):
    import random
    import re
    import time
    with open(f.__globals__["__file__"], encoding="utf-8") as fh:
        src = fh.read()
    for banned in (r"\bsorted\s*\(", r"\.sort\s*\(", r"\bheapq\b", r"\bstatistics\b", r"\bnumpy\b"):
        assert not re.search(banned, src), f"{banned} is not allowed"
    rng = random.Random(123)
    for _ in range(400):
        nums = [rng.randint(-5, 5) for _ in range(rng.randint(1, 12))]
        snap = list(nums)
        k = rng.randint(1, len(nums))
        assert f(nums, k) == sorted(snap)[k - 1], (snap, k)
        assert nums == snap, "input list modified"
    for k in (0, 4):
        try:
            f([1, 2, 3], k)
        except ValueError:
            continue
        raise AssertionError("ValueError expected")
    same = [7] * 200000
    t0 = time.time()
    assert f(same, 100000) == 7
    big = [rng.randint(0, 10 ** 9) for _ in range(200000)]
    assert f(big, 12345) == sorted(big)[12344]
    assert time.time() - t0 < 8, "too slow"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = []  # the prompt has no concrete example

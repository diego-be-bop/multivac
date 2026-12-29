CATEGORY = "algo"
ENTRY = "count_range_sums"
PROMPT = """Implement `count_range_sums(nums: list[int], lo: int, hi: int) -> int`.

Count the contiguous non-empty subarrays of `nums` (which may contain negative numbers) whose
sum lies in the closed range [lo, hi]. It must run in O(n log n) or better: fast for n = 100 000.

Example:
count_range_sums([-2, 5, -1], -2, 2) -> 3      # [-2], [-1], [-2, 5, -1]
"""
REFERENCE = r'''
def count_range_sums(nums, lo, hi):
    pre = [0]
    for x in nums:
        pre.append(pre[-1] + x)

    def sort_count(a):
        if len(a) <= 1:
            return a, 0
        mid = len(a) // 2
        left, cl = sort_count(a[:mid])
        right, cr = sort_count(a[mid:])
        cnt = cl + cr
        i = j = 0
        for x in left:
            while i < len(right) and right[i] - x < lo:
                i += 1
            while j < len(right) and right[j] - x <= hi:
                j += 1
            cnt += j - i
        merged, p, q = [], 0, 0
        while p < len(left) and q < len(right):
            if left[p] <= right[q]:
                merged.append(left[p]); p += 1
            else:
                merged.append(right[q]); q += 1
        merged += left[p:] + right[q:]
        return merged, cnt

    return sort_count(pre)[1]
'''


def check(f):
    import random
    import time
    assert f([-2, 5, -1], -2, 2) == 3
    assert f([], 0, 0) == 0
    assert f([0, 0, 0], 0, 0) == 6
    assert f([1, 2, 3], 10, 20) == 0
    rng = random.Random(115)
    for _ in range(300):
        nums = [rng.randint(-5, 5) for _ in range(rng.randint(0, 15))]
        lo = rng.randint(-8, 8)
        hi = lo + rng.randint(0, 6)
        exp = sum(lo <= sum(nums[i:j]) <= hi for i in range(len(nums)) for j in range(i + 1, len(nums) + 1))
        assert f(list(nums), lo, hi) == exp, (nums, lo, hi)
    big = [rng.randint(-1000, 1000) for _ in range(100000)]
    t0 = time.time()
    f(big, -500, 500)
    assert time.time() - t0 < 10, "too slow"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([-2, 5, -1], -2, 2), 3)]

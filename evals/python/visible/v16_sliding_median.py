CATEGORY = "algo"
ENTRY = "sliding_median"
PROMPT = """Implement `sliding_median(nums: list[int], k: int) -> list[float]`.

Return the median of every contiguous window of size k, from left to right, as floats.
For even k the median is the mean of the two middle values. If k > len(nums) or k <= 0
return an empty list. It must run fast for len(nums) = 100 000 and k = 5 000.

Example:
sliding_median([1, 3, -1, -3, 5, 3, 6, 7], 3) -> [1.0, -1.0, -1.0, 3.0, 5.0, 6.0]
"""
REFERENCE = r'''
import bisect

def sliding_median(nums, k):
    if k <= 0 or k > len(nums):
        return []
    win = sorted(nums[:k])
    out = []
    for i in range(k, len(nums) + 1):
        if k % 2:
            out.append(float(win[k // 2]))
        else:
            out.append((win[k // 2 - 1] + win[k // 2]) / 2)
        if i == len(nums):
            break
        del win[bisect.bisect_left(win, nums[i - k])]
        bisect.insort(win, nums[i])
    return out
'''


def check(f):
    import random
    import statistics
    import time
    assert f([1, 3, -1, -3, 5, 3, 6, 7], 3) == [1.0, -1.0, -1.0, 3.0, 5.0, 6.0]
    assert f([1, 2], 3) == []
    assert f([1, 2], 0) == []
    assert f([4, 1, 7, 2], 2) == [2.5, 4.0, 4.5]
    rng = random.Random(16)
    for _ in range(300):
        nums = [rng.randint(-20, 20) for _ in range(rng.randint(0, 15))]
        k = rng.randint(1, 6)
        exp = [float(statistics.median(nums[i:i + k])) for i in range(len(nums) - k + 1)]
        got = f(list(nums), k)
        assert len(got) == len(exp) and all(abs(a - b) < 1e-9 for a, b in zip(got, exp)), (nums, k)
    big = [rng.randint(-10 ** 9, 10 ** 9) for _ in range(100000)]
    t0 = time.time()
    res = f(big, 5000)
    assert time.time() - t0 < 10, "too slow"
    assert len(res) == 100000 - 5000 + 1
    assert abs(res[1234] - statistics.median(big[1234:1234 + 5000])) < 1e-6


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([1, 3, -1, -3, 5, 3, 6, 7], 3), [1.0, -1.0, -1.0, 3.0, 5.0, 6.0])]

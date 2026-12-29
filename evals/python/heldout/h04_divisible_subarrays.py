CATEGORY = "algo"
ENTRY = "count_divisible_subarrays"
PROMPT = """Implement `count_divisible_subarrays(nums: list[int], k: int) -> int`.

Count the contiguous subarrays of length AT LEAST 2 whose sum is divisible by k
(k >= 1; nums may contain negative numbers and zeros). The list can have up to 100_000
elements, so an O(n^2) solution is too slow.

Examples:
count_divisible_subarrays([4, 5, 0, -2, -3, 1], 5) -> 5
count_divisible_subarrays([5], 5) -> 0
"""
REFERENCE = r'''
from collections import Counter

def count_divisible_subarrays(nums, k):
    prefix = [0]
    for x in nums:
        prefix.append((prefix[-1] + x) % k)
    seen = Counter()
    total = 0
    for j in range(2, len(prefix)):
        seen[prefix[j - 2]] += 1
        total += seen[prefix[j]]
    return total
'''


def check(f):
    import random

    def brute(nums, k):
        return sum(1 for i in range(len(nums)) for j in range(i + 2, len(nums) + 1)
                   if sum(nums[i:j]) % k == 0)

    assert f([], 3) == 0
    assert f([5], 5) == 0
    assert brute([4, 5, 0, -2, -3, 1], 5) == 5  # coerente con l'esempio del testo
    assert f([4, 5, 0, -2, -3, 1], 5) == 5
    assert f([1, 1], 1) == 1
    rng = random.Random(19)
    for _ in range(300):
        nums = [rng.randint(-9, 9) for _ in range(rng.randint(0, 15))]
        k = rng.randint(1, 7)
        assert f(nums, k) == brute(nums, k), (nums, k)
    n = 100_000
    assert f([0] * n, 5) == n * (n - 1) // 2


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([4, 5, 0, -2, -3, 1], 5), 5), (([5], 5), 0)]

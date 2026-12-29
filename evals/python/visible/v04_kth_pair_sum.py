CATEGORY = "algo"
ENTRY = "kth_smallest_pair_sum"
PROMPT = """Implement `kth_smallest_pair_sum(a: list[int], b: list[int], k: int) -> int`.

`a` and `b` are non-empty lists sorted in non-decreasing order. Consider all len(a)*len(b)
sums a[i] + b[j]. Return the k-th smallest of these sums (1-indexed, duplicates count
separately). 1 <= k <= len(a) * len(b). Lists can have up to 10_000 elements each and
k can be up to 10_000, so do not build all the sums.

Example: kth_smallest_pair_sum([1, 7], [3, 4], 3) -> 10   (sums: 4, 5, 10, 11)
"""
REFERENCE = r'''
import heapq

def kth_smallest_pair_sum(a, b, k):
    heap = [(a[i] + b[0], i, 0) for i in range(min(len(a), k))]
    heapq.heapify(heap)
    for _ in range(k - 1):
        _, i, j = heapq.heappop(heap)
        if j + 1 < len(b):
            heapq.heappush(heap, (a[i] + b[j + 1], i, j + 1))
    return heap[0][0]
'''


def check(f):
    import random
    assert f([1, 7], [3, 4], 3) == 10
    assert f([1], [1], 1) == 2
    assert f([1, 1, 2], [1, 2, 3], 2) == 2
    rng = random.Random(11)
    for _ in range(200):
        a = sorted(rng.randint(-20, 20) for _ in range(rng.randint(1, 8)))
        b = sorted(rng.randint(-20, 20) for _ in range(rng.randint(1, 8)))
        sums = sorted(x + y for x in a for y in b)
        k = rng.randint(1, len(sums))
        assert f(a, b, k) == sums[k - 1], (a, b, k)
    big = list(range(10_000))
    assert f(big, big, 1) == 0
    assert f(big, big, 6) == 2
    assert f(big, big, 10_000) == 140


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(([1, 7], [3, 4], 3), 10)]

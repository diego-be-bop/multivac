CATEGORY = "algo"
ENTRY = "prev_smaller_same_digits"
PROMPT = """Implement `prev_smaller_same_digits(n: int) -> int`.

Given a positive integer n, return the largest integer strictly smaller than n that uses
exactly the same multiset of decimal digits as n and has no leading zero.
Return -1 if there is no such integer.

Examples:
prev_smaller_same_digits(531) -> 513
prev_smaller_same_digits(2071) -> 2017
prev_smaller_same_digits(1023) -> -1
"""
REFERENCE = r'''
def prev_smaller_same_digits(n):
    d = list(str(n))
    i = len(d) - 2
    while i >= 0 and d[i] <= d[i + 1]:
        i -= 1
    if i < 0:
        return -1
    j = len(d) - 1
    while d[j] >= d[i]:
        j -= 1
    d[i], d[j] = d[j], d[i]
    d[i + 1:] = reversed(d[i + 1:])
    if d[0] == "0":
        return -1
    return int("".join(d))
'''


def check(f):
    import random
    from itertools import permutations

    def brute(n):
        s = str(n)
        cands = {int("".join(p)) for p in permutations(s) if p[0] != "0"}
        smaller = [c for c in cands if c < n]
        return max(smaller) if smaller else -1

    for n, exp in [(21, 12), (12, -1), (531, 513), (2071, 2017), (1023, -1), (100, -1),
                   (9, -1), (1, -1), (230, 203), (3021, 3012), (1121, 1112)]:
        assert f(n) == exp, (n, f(n), exp)
    rng = random.Random(17)
    for _ in range(400):
        n = rng.randint(1, 9_999_999)
        assert f(n) == brute(n), n
    assert f(987654321987654321) == 987654321987654312


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [((531,), 513), ((2071,), 2017), ((1023,), -1)]

CATEGORY = "algo"
ENTRY = "longest_balanced"
PROMPT = """Implement `longest_balanced(s: str) -> int`.

`s` contains only the characters 'a' and 'b'. Return the length of the longest contiguous
substring that contains the same number of 'a' and 'b'. Return 0 if there is none.
The solution must handle strings of length up to 200_000 quickly.

Examples:
longest_balanced("aabbb") -> 4
longest_balanced("aaa") -> 0
"""
REFERENCE = r'''
def longest_balanced(s):
    first = {0: -1}
    bal = best = 0
    for i, ch in enumerate(s):
        bal += 1 if ch == "a" else -1
        if bal in first:
            best = max(best, i - first[bal])
        else:
            first[bal] = i
    return best
'''


def check(f):
    import random

    def brute(s):
        best = 0
        for i in range(len(s)):
            d = 0
            for j in range(i, len(s)):
                d += 1 if s[j] == "a" else -1
                if d == 0:
                    best = max(best, j - i + 1)
        return best

    assert f("") == 0
    assert f("aaa") == 0
    assert f("ab") == 2
    assert f("aabbb") == 4
    assert f("abba") == 4
    rng = random.Random(7)
    for _ in range(300):
        s = "".join(rng.choice("ab") for _ in range(rng.randint(0, 25)))
        assert f(s) == brute(s), s
    assert f("a" * 100_000 + "b" * 100_000) == 200_000


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(("aabbb",), 4), (("aaa",), 0)]

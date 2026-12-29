CATEGORY = "algo"
ENTRY = "osa_distance"
PROMPT = """Implement `osa_distance(a: str, b: str) -> int`, the optimal string alignment distance.

It is the minimum number of operations that turn `a` into `b`, where each operation costs 1:
insert a character, delete a character, substitute a character, or transpose two ADJACENT
characters. Restriction: no substring may be edited more than once (so, unlike the
unrestricted Damerau-Levenshtein distance, osa_distance("ca", "abc") is 3, not 2).
Strings can be up to 1000 characters long.

Examples:
osa_distance("ab", "ba") -> 1
osa_distance("kitten", "sitting") -> 3
"""
REFERENCE = r'''
def osa_distance(a, b):
    n, m = len(a), len(b)
    d = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        d[i][0] = i
    for j in range(m + 1):
        d[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[n][m]
'''


def check(f):
    import random
    exec(REFERENCE, ns := {})
    ref = ns["osa_distance"]
    assert f("", "") == 0
    assert f("abc", "") == 3
    assert f("", "ab") == 2
    assert f("ab", "ba") == 1
    assert f("ca", "abc") == 3
    assert f("kitten", "sitting") == 3
    assert f("abcdef", "abcdef") == 0
    assert f("abcd", "acbd") == 1
    rng = random.Random(37)
    for _ in range(300):
        a = "".join(rng.choice("abc") for _ in range(rng.randint(0, 7)))
        b = "".join(rng.choice("abc") for _ in range(rng.randint(0, 7)))
        assert f(a, b) == ref(a, b), (a, b)
    a = "".join(rng.choice("abcd") for _ in range(800))
    b = "".join(rng.choice("abcd") for _ in range(800))
    assert f(a, b) == ref(a, b)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(("ab", "ba"), 1), (("kitten", "sitting"), 3), (("ca", "abc"), 3)]

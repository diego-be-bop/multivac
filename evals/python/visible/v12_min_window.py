CATEGORY = "algo"
ENTRY = "min_window"
PROMPT = """Implement `min_window(s: str, chars: str) -> str`.

Return the shortest contiguous substring of `s` that contains every character of `chars`,
counting multiplicity (if `chars` contains 'a' twice, the substring needs at least two 'a').
If several substrings have the minimum length, return the leftmost one. Return "" if no
such substring exists or if `chars` is empty. It must run in O(len(s) + len(chars)) for
strings of length up to 100_000.

Examples:
min_window("ADOBECODEBANC", "ABC") -> "BANC"
min_window("aa", "aa") -> "aa"
"""
REFERENCE = r'''
from collections import Counter

def min_window(s, chars):
    if not chars:
        return ""
    need = Counter(chars)
    missing = len(chars)
    best = (float("inf"), 0, 0)
    left = 0
    for right, ch in enumerate(s):
        if need[ch] > 0:
            missing -= 1
        need[ch] -= 1
        while missing == 0:
            if right - left + 1 < best[0]:
                best = (right - left + 1, left, right + 1)
            need[s[left]] += 1
            if need[s[left]] > 0:
                missing += 1
            left += 1
    return "" if best[0] == float("inf") else s[best[1]:best[2]]
'''


def check(f):
    import random
    from collections import Counter

    def brute(s, chars):
        if not chars:
            return ""
        need = Counter(chars)
        for length in range(1, len(s) + 1):
            for i in range(len(s) - length + 1):
                sub = Counter(s[i:i + length])
                if all(sub[c] >= n for c, n in need.items()):
                    return s[i:i + length]
        return ""

    assert f("ADOBECODEBANC", "ABC") == "BANC"
    assert f("aa", "aa") == "aa"
    assert f("a", "aa") == ""
    assert f("abc", "") == ""
    assert f("", "a") == ""
    assert f("abab", "ab") == "ab"
    rng = random.Random(13)
    for _ in range(300):
        s = "".join(rng.choice("abc") for _ in range(rng.randint(0, 14)))
        c = "".join(rng.choice("abc") for _ in range(rng.randint(0, 4)))
        assert f(s, c) == brute(s, c), (s, c)
    big = "x" * 99_998 + "yz"
    assert f(big, "zy") == "yz"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(("ADOBECODEBANC", "ABC"), "BANC"), (("aa", "aa"), "aa")]

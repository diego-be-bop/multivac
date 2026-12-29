CATEGORY = "algo"
ENTRY = "ladder_length"
PROMPT = """Implement `ladder_length(begin: str, end: str, words: list[str]) -> int`.

A transformation sequence goes from `begin` to `end` changing exactly one letter at a time;
every intermediate word and `end` itself must be in `words` (`begin` need not be). All words
have the same length and are lowercase. Return the number of words in the shortest sequence,
counting both begin and end, or 0 if there is none. If begin == end return 1.
It must be fast for 5 000 words of length 5.

Example:
ladder_length("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]) -> 5
"""
REFERENCE = r'''
from collections import defaultdict, deque

def ladder_length(begin, end, words):
    if begin == end:
        return 1
    wordset = set(words)
    if end not in wordset:
        return 0
    buckets = defaultdict(list)
    for w in wordset | {begin}:
        for i in range(len(w)):
            buckets[w[:i] + "*" + w[i + 1:]].append(w)
    seen = {begin}
    q = deque([(begin, 1)])
    while q:
        w, d = q.popleft()
        for i in range(len(w)):
            key = w[:i] + "*" + w[i + 1:]
            for nxt in buckets.pop(key, []):
                if nxt == end:
                    return d + 1
                if nxt not in seen and nxt in wordset:
                    seen.add(nxt)
                    q.append((nxt, d + 1))
    return 0
'''


def check(f):
    import random
    import string
    import time
    from collections import deque
    assert f("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]) == 5
    assert f("hit", "cog", ["hot", "dot", "dog", "lot", "log"]) == 0
    assert f("abc", "abc", []) == 1
    assert f("a", "c", ["a", "b", "c"]) == 2

    def brute(b, e, words):
        if b == e:
            return 1
        ws = set(words)
        q, seen = deque([(b, 1)]), {b}
        while q:
            w, d = q.popleft()
            for x in ws:
                if x not in seen and sum(p != r for p, r in zip(w, x)) == 1:
                    if x == e:
                        return d + 1
                    seen.add(x)
                    q.append((x, d + 1))
        return 0

    rng = random.Random(116)
    for _ in range(300):
        L = rng.randint(1, 3)
        alpha = "abc"
        words = ["".join(rng.choice(alpha) for _ in range(L)) for _ in range(rng.randint(0, 12))]
        b = "".join(rng.choice(alpha) for _ in range(L))
        e = "".join(rng.choice(alpha) for _ in range(L))
        assert f(b, e, list(words)) == brute(b, e, words), (b, e, words)
    words = ["".join(rng.choice(string.ascii_lowercase[:8]) for _ in range(5)) for _ in range(5000)]
    t0 = time.time()
    f(words[0], words[1], words)
    assert time.time() - t0 < 5, "too slow"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(("hit", "cog", ["hot", "dot", "dog", "lot", "log", "cog"]), 5)]

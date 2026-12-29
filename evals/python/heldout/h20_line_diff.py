CATEGORY = "strings"
ENTRY = "line_diff"
PROMPT = """Implement `line_diff(a: list[str], b: list[str]) -> list[tuple[str, str]]` without difflib.

Return an edit script that turns the list of lines `a` into `b`: a list of pairs (op, line)
where op is "=" (line kept, present in both), "-" (line of a removed) or "+" (line of b
inserted). Reading the script in order, the "=" and "-" lines must give back `a` and the "="
and "+" lines must give back `b`. The script must be minimal: the number of "-" and "+"
entries must be as small as possible (i.e. it keeps a longest common subsequence of lines).
Any minimal script is accepted. Must handle 2 000 x 2 000 lines in a few seconds.

Example:
line_diff(["a", "b", "c"], ["a", "c", "d"]) -> [("=", "a"), ("-", "b"), ("=", "c"), ("+", "d")]
"""
REFERENCE = r'''
def line_diff(a, b):
    n, m = len(a), len(b)
    L = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        ai, Li, Li1 = a[i], L[i], L[i + 1]
        for j in range(m - 1, -1, -1):
            Li[j] = Li1[j + 1] + 1 if ai == b[j] else max(Li1[j], Li[j + 1])
    out, i, j = [], 0, 0
    while i < n and j < m:
        if a[i] == b[j]:
            out.append(("=", a[i])); i += 1; j += 1
        elif L[i + 1][j] >= L[i][j + 1]:
            out.append(("-", a[i])); i += 1
        else:
            out.append(("+", b[j])); j += 1
    out += [("-", x) for x in a[i:]] + [("+", x) for x in b[j:]]
    return out
'''


def check(f):
    import random
    import time

    def lcs(a, b):
        prev = [0] * (len(b) + 1)
        for x in a:
            cur = [0]
            for j, y in enumerate(b):
                cur.append(prev[j] + 1 if x == y else max(prev[j + 1], cur[j]))
            prev = cur
        return prev[-1]

    def verify(a, b):
        s = [tuple(x) for x in f(list(a), list(b))]
        assert all(op in ("=", "-", "+") for op, _ in s), s
        assert [l for op, l in s if op != "+"] == a, ("does not rebuild a", a, b, s)
        assert [l for op, l in s if op != "-"] == b, ("does not rebuild b", a, b, s)
        edits = sum(op != "=" for op, _ in s)
        assert edits == len(a) + len(b) - 2 * lcs(a, b), ("not minimal", a, b, s)

    verify(["a", "b", "c"], ["a", "c", "d"])
    verify([], [])
    verify([], ["x"])
    verify(["x", "x"], [])
    verify(["a", "b"], ["b", "a"])
    rng = random.Random(120)
    for _ in range(300):
        a = [rng.choice("abcd") for _ in range(rng.randint(0, 10))]
        b = [rng.choice("abcd") for _ in range(rng.randint(0, 10))]
        verify(a, b)
    a = [f"line {rng.randint(0, 300)}" for _ in range(2000)]
    b = [x if rng.random() < 0.8 else "changed" for x in a]
    t0 = time.time()
    f(a, b)
    assert time.time() - t0 < 12, "too slow"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
def _h20_cmp(got, expected):
    # "Any minimal script is accepted": the script must rebuild a and b with as many
    # edits as the example in the prompt (2)
    a, b = ["a", "b", "c"], ["a", "c", "d"]
    s = [tuple(x) for x in got]
    return ([l for op, l in s if op in "=-"] == a and [l for op, l in s if op in "=+"] == b
            and all(op in ("=", "-", "+") for op, _ in s)
            and sum(op != "=" for op, _ in s) == sum(op != "=" for op, _ in expected))


EXAMPLES = [((["a", "b", "c"], ["a", "c", "d"]), [("=", "a"), ("-", "b"), ("=", "c"), ("+", "d")])]
EXAMPLE_CMP = _h20_cmp

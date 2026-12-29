CATEGORY = "strings"
ENTRY = "compress_runs"
PROMPT = """Implement `compress_runs(s: str) -> str`.

`s` contains only ASCII letters (case-sensitive). Replace every run of the same character
with the character followed by the run length, but omit the length when it is 1.

Examples:
compress_runs("aaabccdddd") -> "a3bc2d4"
compress_runs("aAAa") -> "aA2a"
"""
REFERENCE = r'''
from itertools import groupby

def compress_runs(s):
    out = []
    for ch, grp in groupby(s):
        n = len(list(grp))
        out.append(ch if n == 1 else f"{ch}{n}")
    return "".join(out)
'''


def check(f):
    assert f("") == ""
    assert f("a") == "a"
    assert f("abc") == "abc"
    assert f("aaabccdddd") == "a3bc2d4"
    assert f("aAAa") == "aA2a"
    assert f("z" * 12) == "z12"
    assert f("bbbbbbbbbba") == "b10a"
    assert f("xy" * 3) == "xyxyxy"


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(("aaabccdddd",), "a3bc2d4"), (("aAAa",), "aA2a")]

CATEGORY = "debug"
ENTRY = "rle_decode"
PROMPT = """The function below should decode a run-length encoded string: each run is a positive
count (one or more digits, no leading zeros) followed by a single non-digit character, e.g.
"3a2b10c" -> "aaabb" + "c" * 10. It must raise ValueError for invalid input: a count of 0 or
with leading zeros, a character without a count, or a count at the end without a character.
The empty string decodes to "". It has bugs. Fix it and return the corrected function.

```python
def rle_decode(s):
    out = []
    count = ""
    for ch in s:
        if ch.isdigit():
            count = ch
        else:
            if count == "0":
                raise ValueError(s)
            out.append(ch * int(count or 1))
            count = ""
    return "".join(out)
```
"""
REFERENCE = r'''
def rle_decode(s):
    out = []
    count = ""
    for ch in s:
        if ch.isdigit():
            count += ch
        else:
            if not count or count[0] == "0":
                raise ValueError(s)
            out.append(ch * int(count))
            count = ""
    if count:
        raise ValueError(s)
    return "".join(out)
'''


def check(f):
    assert f("3a2b10c") == "aaabb" + "c" * 10
    assert f("") == ""
    assert f("1x") == "x"
    assert f("2 3-") == "  ---"
    assert f("12z1y") == "z" * 12 + "y"
    for bad in ["a", "3a b", "0a", "05a", "3a2", "10", "2a0b"]:
        try:
            f(bad)
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {bad!r}")


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(("3a2b10c",), "aaabb" + "c" * 10), (("",), "")]

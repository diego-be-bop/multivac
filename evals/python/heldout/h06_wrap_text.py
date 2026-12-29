CATEGORY = "strings"
ENTRY = "wrap_text"
PROMPT = """Implement `wrap_text(text: str, width: int) -> list[str]` (width >= 1).

Split `text` into words on any whitespace. Build lines greedily: append the next word to
the current line (separated by a single space) if the line stays within `width`
characters, otherwise start a new line with that word. A word longer than `width` is first
cut into chunks of exactly `width` characters (the last chunk may be shorter) and each
chunk is then treated as a separate word. Return the list of lines; return [] if the text
has no words. Do not use the textwrap module.

Example:
wrap_text("the quick brown fox", 10) -> ["the quick", "brown fox"]
"""
REFERENCE = r'''
def wrap_text(text, width):
    words = []
    for w in text.split():
        words.extend(w[i:i + width] for i in range(0, len(w), width))
    lines = []
    cur = ""
    for w in words:
        if not cur:
            cur = w
        elif len(cur) + 1 + len(w) <= width:
            cur += " " + w
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines
'''


def check(f):
    assert f("", 5) == []
    assert f("   \n ", 5) == []
    assert f("the quick brown fox", 10) == ["the quick", "brown fox"]
    assert f("a b c d", 3) == ["a b", "c d"]
    assert f("abcdefghij xy", 4) == ["abcd", "efgh", "ij", "xy"]
    assert f("abcdefgh", 4) == ["abcd", "efgh"]
    assert f("ab abcdefg", 5) == ["ab", "abcde", "fg"]
    assert f("one\ttwo\nthree", 7) == ["one two", "three"]
    assert f("x y", 1) == ["x", "y"]
    assert f("hello world", 11) == ["hello world"]


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(("the quick brown fox", 10), ["the quick", "brown fox"])]

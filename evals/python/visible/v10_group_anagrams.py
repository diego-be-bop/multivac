CATEGORY = "stdlib"
ENTRY = "group_anagrams"
PROMPT = """Implement `group_anagrams(words: list[str]) -> list[list[str]]`.

Group the words that are anagrams of each other (case-sensitive: "Ab" and "ba" are NOT
anagrams). Duplicated words stay in the output. Sort the words inside each group
alphabetically, then sort the groups by their first word.

Example:
group_anagrams(["tea", "eat", "bat", "ate", "tab", "x"])
-> [["ate", "eat", "tea"], ["bat", "tab"], ["x"]]
"""
REFERENCE = r'''
from collections import defaultdict

def group_anagrams(words):
    groups = defaultdict(list)
    for w in words:
        groups["".join(sorted(w))].append(w)
    return sorted((sorted(g) for g in groups.values()), key=lambda g: g[0])
'''


def check(f):
    assert f([]) == []
    assert f(["tea", "eat", "bat", "ate", "tab", "x"]) == [["ate", "eat", "tea"], ["bat", "tab"], ["x"]]
    assert f(["Ab", "ba", "bA"]) == [["Ab", "bA"], ["ba"]]
    assert f(["aa", "aa", "a"]) == [["a"], ["aa", "aa"]]
    assert f(["", "", "b"]) == [["", ""], ["b"]]
    assert f(["zx", "xz", "ab"]) == [["ab"], ["xz", "zx"]]


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    ((["tea", "eat", "bat", "ate", "tab", "x"],), [["ate", "eat", "tea"], ["bat", "tab"], ["x"]]),
]

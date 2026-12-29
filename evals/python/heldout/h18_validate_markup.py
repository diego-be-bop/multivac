CATEGORY = "strings"
ENTRY = "validate_markup"
PROMPT = """Implement `validate_markup(s: str) -> bool` (no html/xml libraries).

`s` is text mixed with tags. A tag starts with "<" and ends at the next ">":
- opening tag: "<name>" or "<name attrs>" where attrs is any text not containing "<" or ">"
  and separated from the name by at least one space;
- closing tag: "</name>" (no attributes, no spaces);
- self-closing tag: "<name/>" or "<name attrs/>" (the "/" right before ">").
A name is a letter followed by letters or digits; names are case-insensitive ("<B>...</b>" is
fine). Return True if every "<" starts a valid tag and the tags are properly nested (every
closing tag matches the most recent unclosed opening tag and nothing stays open). Text between
tags may contain any character except "<"; a lone ">" in text is allowed.

Examples:
validate_markup("<p class='x'>Hi <b>there</B><br/></p>") -> True
validate_markup("<a><b></a></b>") -> False
validate_markup("1 < 2") -> False
"""
REFERENCE = r'''
import re

_TAG = re.compile(r"<(/?)([A-Za-z][A-Za-z0-9]*)((?: [^<>]*?)?)(/?)>")

def validate_markup(s):
    stack = []
    i = 0
    while True:
        j = s.find("<", i)
        if j == -1:
            break
        m = _TAG.match(s, j)
        if not m:
            return False
        closing, name, attrs, selfclose = m.groups()
        name = name.lower()
        if closing:
            if attrs or selfclose or not stack or stack.pop() != name:
                return False
        elif not selfclose:
            stack.append(name)
        i = m.end()
    return not stack
'''


def check(f):
    import random
    assert f("<p class='x'>Hi <b>there</B><br/></p>") is True
    assert f("<a><b></a></b>") is False
    assert f("1 < 2") is False
    cases = {
        "": True, "plain text > ok": True, "<a></a>": True, "<a>": False, "</a>": False,
        "<a/>": True, "<a />": True, "<img src=x.png />": True, "<a x='1'><b/></a>": True,
        "<1a></1a>": False, "<a></ a>": False, "</a x>": False, "<a></a/>": False,
        "<a><b></b></a></a>": False, "<a b<c>": False, "<>": False, "< a></a>": False,
        "<h1>T</H1>": True, "<a>x<b>y<c/>z</b></a>w": True, "<abc": False, "<a1 k='v'></A1>": True,
        "<ab></a>": False, "<a/ >": False,
    }
    for s, exp in cases.items():
        assert f(s) is exp, (s, exp)
    rng = random.Random(118)

    def gen(d):
        out = []
        for _ in range(rng.randint(0, 3)):
            r = rng.random()
            name = rng.choice(["a", "b", "p", "div", "h2"])
            if r < 0.3:
                out.append(rng.choice(["x", "y z", " > ", "1"]))
            elif r < 0.5:
                out.append(f"<{name}{rng.choice(['', ' k=v', ' a b'])}/>")
            elif d > 0:
                shown = name.upper() if rng.random() < 0.3 else name
                out.append(f"<{name}{rng.choice(['', ' id=1'])}>{gen(d - 1)}</{shown}>")
        return "".join(out)

    for _ in range(200):
        s = gen(3)
        assert f(s) is True, s
        closers = [i for i in range(len(s)) if s.startswith("</", i)]
        if closers:
            k = rng.choice(closers)
            j = s.index(">", k)
            assert f(s[:k] + s[j + 1:]) is False, ("missing closing tag", s)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (("<p class='x'>Hi <b>there</B><br/></p>",), True),
    (("<a><b></a></b>",), False),
    (("1 < 2",), False),
]

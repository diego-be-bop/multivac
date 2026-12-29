CATEGORY = "strings"
ENTRY = "render"
PROMPT = """Implement `render(template: str, context: dict) -> str`.

Placeholders have the form {{ path }} with optional spaces inside the braces. `path` is a
dot-separated list of parts; each part looks up a key in a dict, or, if the current object
is a list and the part is a non-negative integer, an index in that list. The value found is
converted with str(). Rules:
- A missing key, an out-of-range index or a lookup on any other type raises KeyError.
- "\\{{" (a backslash followed by two opening braces) produces a literal "{{" and is not a
  placeholder start.
- A "{{" with no closing "}}" or an empty path raises ValueError.
- Everything else is copied unchanged (single braces included).

Examples:
render("Hi {{ user.name }}, you have {{user.msgs.0}}!", {"user": {"name": "Ann", "msgs": [3]}})
-> "Hi Ann, you have 3!"
render("\\\\{{ x }} = {{x}}", {"x": 1}) -> "{{ x }} = 1"
"""
REFERENCE = r'''
def _lookup(ctx, path):
    cur = ctx
    for part in path.split("."):
        if isinstance(cur, dict):
            if part not in cur:
                raise KeyError(path)
            cur = cur[part]
        elif isinstance(cur, list) and part.isdigit():
            idx = int(part)
            if idx >= len(cur):
                raise KeyError(path)
            cur = cur[idx]
        else:
            raise KeyError(path)
    return cur

def render(template, context):
    out = []
    i = 0
    n = len(template)
    while i < n:
        if template.startswith("\\{{", i):
            out.append("{{")
            i += 3
        elif template.startswith("{{", i):
            j = template.find("}}", i + 2)
            if j == -1:
                raise ValueError("unclosed placeholder")
            path = template[i + 2:j].strip()
            if not path:
                raise ValueError("empty placeholder")
            out.append(str(_lookup(context, path)))
            i = j + 2
        else:
            out.append(template[i])
            i += 1
    return "".join(out)
'''


def check(f):
    assert f("Hi {{ user.name }}, you have {{user.msgs.0}}!",
             {"user": {"name": "Ann", "msgs": [3]}}) == "Hi Ann, you have 3!"
    assert f("\\{{ x }} = {{x}}", {"x": 1}) == "{{ x }} = 1"
    assert f("no placeholders {here}", {}) == "no placeholders {here}"
    assert f("{{a}}{{b}}", {"a": None, "b": [1, 2]}) == "None[1, 2]"
    assert f("{{ m.1.k }}", {"m": [{"k": 0}, {"k": "v"}]}) == "v"
    assert f("{{ d.0 }}", {"d": {"0": "zero"}}) == "zero"
    assert f("", {}) == ""
    for tpl, ctx in [("{{ missing }}", {}), ("{{ a.b }}", {"a": 5}), ("{{ l.3 }}", {"l": [1]}),
                     ("{{ l.x }}", {"l": [1]}), ("{{ s.0 }}", {"s": "abc"})]:
        try:
            f(tpl, ctx)
        except KeyError:
            continue
        raise AssertionError(f"KeyError expected for {tpl!r}")
    for tpl in ["{{ open", "{{ }}", "{{}}"]:
        try:
            f(tpl, {})
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {tpl!r}")


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (("Hi {{ user.name }}, you have {{user.msgs.0}}!", {"user": {"name": "Ann", "msgs": [3]}}),
     "Hi Ann, you have 3!"),
    (("\\{{ x }} = {{x}}", {"x": 1}), "{{ x }} = 1"),
]

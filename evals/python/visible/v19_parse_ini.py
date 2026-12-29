CATEGORY = "strings"
ENTRY = "parse_ini"
PROMPT = """Implement `parse_ini(text: str) -> dict[str, dict[str, str]]` without using configparser.

Rules, applied line by line:
- Leading/trailing whitespace of every line is ignored; empty lines are skipped.
- Lines starting with ";" or "#" are comments.
- "[name]" starts a section; the name is stripped of surrounding spaces and is case-sensitive.
  A section that appears again continues the existing one. Keys before any section go to
  the section "DEFAULT".
- "key = value" (also "key=value"): split at the FIRST "="; key and value are stripped; keys
  are case-insensitive and stored lowercase; a repeated key overwrites the previous value.
- If the value starts with a double quote it must end with a matching double quote; the
  quotes are removed and the content is kept verbatim (spaces, ";" and "#" included).
  Otherwise an inline comment starting with " ;" or " #" (whitespace then ; or #) is removed
  and the value stripped again.
- Anything else (no "=", empty key, unterminated quote, "[" without "]") raises ValueError.
Every section that appears is present in the result, even if empty. "DEFAULT" is present only
if it received keys.

Example:
parse_ini("name = x\\n[db]\\nHost = local ; main\\npass = \\"a ;b\\"\\n[empty]")
-> {"DEFAULT": {"name": "x"}, "db": {"host": "local", "pass": "a ;b"}, "empty": {}}
"""
REFERENCE = r'''
import re

def parse_ini(text):
    out = {}
    cur = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line[0] in ";#":
            continue
        if line.startswith("["):
            if not line.endswith("]"):
                raise ValueError(raw)
            cur = line[1:-1].strip()
            out.setdefault(cur, {})
            continue
        if "=" not in line:
            raise ValueError(raw)
        key, value = line.split("=", 1)
        key, value = key.strip().lower(), value.strip()
        if not key:
            raise ValueError(raw)
        if value.startswith('"'):
            if len(value) < 2 or not value.endswith('"'):
                raise ValueError(raw)
            value = value[1:-1]
        else:
            value = re.split(r"\s[;#]", value, maxsplit=1)[0].strip()
        sec = cur if cur is not None else "DEFAULT"
        out.setdefault(sec, {})[key] = value
    return out
'''


def check(f):
    assert f('name = x\n[db]\nHost = local ; main\npass = "a ;b"\n[empty]') == {
        "DEFAULT": {"name": "x"}, "db": {"host": "local", "pass": "a ;b"}, "empty": {}}
    assert f("") == {}
    assert f("; only comment\n# another\n\n") == {}
    text = """
    [ Server ]
    port=8080
    PORT = 9090   # override
    path = /a=b
    url = http://x/#frag
    note = "  spaced  "
    [Client]
    retries = 3
    [ Server ]
    mode =
    tag = a;b
    """
    assert f(text) == {"Server": {"port": "9090", "path": "/a=b", "url": "http://x/#frag",
                                  "note": "  spaced  ", "mode": "", "tag": "a;b"},
                       "Client": {"retries": "3"}}
    assert f('k = ""') == {"DEFAULT": {"k": ""}}
    for bad in ["just text", "= value", '[a]\nk = "open', "[broken", 'k = "', "[a]\nx"]:
        try:
            f(bad)
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {bad!r}")


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (("name = x\n[db]\nHost = local ; main\npass = \"a ;b\"\n[empty]",),
     {"DEFAULT": {"name": "x"}, "db": {"host": "local", "pass": "a ;b"}, "empty": {}}),
]

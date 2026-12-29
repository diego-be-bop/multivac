CATEGORY = "strings"
ENTRY = "parse_duration"
PROMPT = """Implement `parse_duration(text: str) -> int` returning a number of seconds.

`text` contains one or more tokens separated by whitespace (leading/trailing whitespace is
allowed). Each token is a non-negative integer immediately followed by a unit:
'd' (days), 'h' (hours), 'm' (minutes), 's' (seconds). Tokens can appear in any order but
each unit may appear at most once.
Raise ValueError for: empty input, unknown units, missing numbers, non-integer or negative
numbers, repeated units, or any other malformed token.

Examples:
parse_duration("1h 30m 15s") -> 5415
parse_duration("15s 1d") -> 86415
"""
REFERENCE = r'''
import re

def parse_duration(text):
    mult = {"d": 86400, "h": 3600, "m": 60, "s": 1}
    tokens = text.split()
    if not tokens:
        raise ValueError("empty")
    seen = set()
    total = 0
    for tok in tokens:
        m = re.fullmatch(r"(\d+)([dhms])", tok)
        if not m:
            raise ValueError(tok)
        unit = m.group(2)
        if unit in seen:
            raise ValueError("repeated unit")
        seen.add(unit)
        total += int(m.group(1)) * mult[unit]
    return total
'''


def check(f):
    def raises(x):
        try:
            f(x)
        except ValueError:
            return True
        return False

    assert f("90m") == 5400
    assert f("1h 30m 15s") == 5415
    assert f("15s 1d") == 86415
    assert f("  2h   ") == 7200
    assert f("0s") == 0
    assert f("1d\t1h\n1m 1s") == 90061
    for bad in ["", "   ", "1h 2h", "1x", "h", "1.5h", "-1h", "1h30m", "10", "1 h", "+3m"]:
        assert raises(bad), bad


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(("1h 30m 15s",), 5415), (("15s 1d",), 86415)]

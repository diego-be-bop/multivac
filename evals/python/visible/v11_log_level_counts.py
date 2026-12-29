CATEGORY = "stdlib"
ENTRY = "log_level_counts"
PROMPT = """Implement `log_level_counts(lines: list[str]) -> dict[str, dict[str, int]]`.

Each valid line has the form "YYYY-MM-DD HH:MM:SS LEVEL message..." where the date and
time are real calendar values (e.g. 2026-02-30 or 24:00:00 are invalid), LEVEL is one of
DEBUG, INFO, WARNING, ERROR (uppercase) and the message is optional.
Ignore every malformed line. Return a dict mapping each date string to a dict that maps
each level seen on that date to its count (levels with zero count are not included).

Example:
log_level_counts(["2026-12-01 10:00:00 INFO start", "2026-12-01 10:00:05 INFO ok",
                  "bad line", "2026-12-02 00:00:00 ERROR boom"])
-> {"2026-12-01": {"INFO": 2}, "2026-12-02": {"ERROR": 1}}
"""
REFERENCE = r'''
from datetime import datetime

LEVELS = {"DEBUG", "INFO", "WARNING", "ERROR"}

def log_level_counts(lines):
    out = {}
    for line in lines:
        parts = line.split(maxsplit=3)
        if len(parts) < 3 or parts[2] not in LEVELS:
            continue
        d, t, level = parts[0], parts[1], parts[2]
        if len(d) != 10 or len(t) != 8:
            continue
        try:
            datetime.strptime(d + " " + t, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            continue
        day = out.setdefault(d, {})
        day[level] = day.get(level, 0) + 1
    return out
'''


def check(f):
    lines = [
        "2026-12-01 10:00:00 INFO start",
        "2026-12-01 10:00:05 INFO ok",
        "2026-12-01 10:00:06 WARNING disk 91%",
        "2026-12-02 00:00:00 ERROR boom",
        "2026-12-02 23:59:59 DEBUG",
        "bad line",
        "",
        "2026-02-30 10:00:00 INFO impossible date",
        "2026-12-01 24:00:00 INFO impossible time",
        "2026-12-01 10:00:00 info lowercase level",
        "2026-12-01 10:00:00 TRACE unknown level",
        "2026-12-01 10:00 INFO short time",
        "01-12-2026 10:00:00 INFO wrong order",
    ]
    assert f(lines) == {
        "2026-12-01": {"INFO": 2, "WARNING": 1},
        "2026-12-02": {"ERROR": 1, "DEBUG": 1},
    }
    assert f([]) == {}
    assert f(["2024-02-29 12:00:00 ERROR leap"]) == {"2024-02-29": {"ERROR": 1}}
    assert f(["2025-02-29 12:00:00 ERROR not leap"]) == {}


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    ((["2026-12-01 10:00:00 INFO start", "2026-12-01 10:00:05 INFO ok",
       "bad line", "2026-12-02 00:00:00 ERROR boom"],),
     {"2026-12-01": {"INFO": 2}, "2026-12-02": {"ERROR": 1}}),
]

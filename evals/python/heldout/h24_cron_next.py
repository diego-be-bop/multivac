CATEGORY = "stdlib"
ENTRY = "cron_next"
PROMPT = """Implement `cron_next(expr: str, after: datetime.datetime) -> datetime.datetime`.

`expr` has 5 space-separated fields: minute (0-59), hour (0-23), day of month (1-31),
month (1-12), day of week (0-6, 0 = Sunday). Each field is a comma-separated list of items;
an item is "*", "N", "A-B" (A <= B), "*/S" or "A-B/S" (every S-th value starting from the
first one of the range; S >= 1). Out-of-range numbers or any other syntax raise ValueError.
Day rule (as in classic cron): if both day-of-month and day-of-week are restricted (the field
is not exactly "*"), a day matches when EITHER matches; otherwise both must match.
Return the first datetime with seconds and microseconds equal to 0 that is strictly later
than `after` and matches all fields. If no time matches within the next 5 years (e.g.
"0 0 31 2 *"), raise ValueError.

Examples:
cron_next("*/15 9-17 * * 1-5", datetime(2026, 12, 19, 10, 7)) -> datetime(2026, 12, 21, 9, 0)
cron_next("0 0 13 * 5", datetime(2026, 12, 1)) -> datetime(2026, 12, 4, 0, 0)
"""
REFERENCE = r'''
from datetime import datetime, timedelta

def _field(text, lo, hi):
    vals = set()
    for item in text.split(","):
        rng, _, step = item.partition("/")
        if step:
            if not step.isdigit() or int(step) < 1:
                raise ValueError(item)
            step = int(step)
        else:
            step = 1
        if rng == "*":
            a, b = lo, hi
        elif "-" in rng:
            a, _, b = rng.partition("-")
            if not (a.isdigit() and b.isdigit()):
                raise ValueError(item)
            a, b = int(a), int(b)
        elif rng.isdigit() and step == 1 and "/" not in item:
            a = b = int(rng)
        else:
            raise ValueError(item)
        if not (lo <= a <= b <= hi):
            raise ValueError(item)
        vals.update(range(a, b + 1, step))
    return vals

def cron_next(expr, after):
    parts = expr.split()
    if len(parts) != 5:
        raise ValueError(expr)
    mins = _field(parts[0], 0, 59)
    hours = _field(parts[1], 0, 23)
    doms = _field(parts[2], 1, 31)
    months = _field(parts[3], 1, 12)
    dows = _field(parts[4], 0, 6)
    dom_r, dow_r = parts[2] != "*", parts[4] != "*"
    start = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
    day = start.replace(hour=0, minute=0)
    for _ in range(5 * 366 + 1):
        if day.month in months:
            dm = day.day in doms
            dw = (day.weekday() + 1) % 7 in dows
            if (dm or dw) if (dom_r and dow_r) else (dm and dw):
                for h in sorted(hours):
                    for m in sorted(mins):
                        t = day.replace(hour=h, minute=m)
                        if t >= start:
                            return t
        day += timedelta(days=1)
    raise ValueError("no match within 5 years")
'''


def check(f):
    import random
    from datetime import datetime, timedelta
    D = datetime
    assert f("*/15 9-17 * * 1-5", D(2026, 12, 19, 10, 7)) == D(2026, 12, 21, 9, 0)
    assert f("0 0 13 * 5", D(2026, 12, 1)) == D(2026, 12, 4, 0, 0)
    assert f("* * * * *", D(2026, 12, 31, 23, 59, 30)) == D(2027, 1, 1, 0, 0)
    assert f("30 8 * * *", D(2026, 12, 19, 8, 30)) == D(2026, 12, 20, 8, 30)
    assert f("0 0 29 2 *", D(2026, 3, 1)) == D(2028, 2, 29, 0, 0)
    assert f("5,10-12/2 1 1 1,7 *", D(2026, 6, 1)) == D(2026, 7, 1, 1, 5)
    assert f("0 12 * * 0", D(2026, 12, 19, 13)) == D(2026, 12, 20, 12, 0)
    for bad in ["* * * *", "60 * * * *", "* 24 * * *", "* * 0 * *", "* * * 13 *", "* * * * 7",
                "5-1 * * * *", "*/0 * * * *", "a * * * *", "1/5 * * * *", "* * * * * *", "1,,2 * * * *",
                "0 0 31 2 *"]:
        try:
            f(bad, D(2026, 1, 1))
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {bad!r}")

    def expand(field, lo, hi):
        out = set()
        for item in field.split(","):
            base, step = (item.split("/") + ["1"])[:2]
            a, b = (lo, hi) if base == "*" else (map(int, base.split("-")) if "-" in base else (int(base), int(base)))
            out |= set(range(a, b + 1, int(step)))
        return out

    def brute(expr, after):
        mi, ho, dm, mo, dw = expr.split()
        M, H, DM, MO, DW = expand(mi, 0, 59), expand(ho, 0, 23), expand(dm, 1, 31), expand(mo, 1, 12), expand(dw, 0, 6)
        t = after.replace(second=0, microsecond=0) + timedelta(minutes=1)
        while True:
            day_ok_dom = t.day in DM
            day_ok_dow = t.isoweekday() % 7 in DW
            both = dm != "*" and dw != "*"
            day_ok = (day_ok_dom or day_ok_dow) if both else (day_ok_dom and day_ok_dow)
            if t.month in MO and day_ok:
                if t.hour in H and t.minute in M:
                    return t
                t += timedelta(minutes=1)
            else:
                t = (t + timedelta(days=1)).replace(hour=0, minute=0)

    rng = random.Random(124)
    pick = lambda opts: rng.choice(opts)
    for _ in range(150):
        expr = " ".join([
            pick(["*", "0", "*/7", "15,45", "10-20/5", "59"]),
            pick(["*", "0", "9-17", "*/6", "23", "3,15"]),
            pick(["*", "*", "1", "15-20", "*/10", "31"]),
            pick(["*", "*", "*", "2", "6-8", "1,12"]),
            pick(["*", "*", "1-5", "0", "6", "*/3"]),
        ])
        fields = expr.split()
        if fields[2] == "31" and fields[3] == "2" and fields[4] == "*":
            continue  # 31 February never exists
        after = D(2026, 1, 1) + timedelta(minutes=rng.randint(0, 2 * 365 * 1440))
        assert f(expr, after) == brute(expr, after), (expr, after)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
def _h24(expr, *after):
    from datetime import datetime
    return lambda: (expr, datetime(*after))


def _h24_cmp(got, expected):
    from datetime import datetime
    return got == datetime(*expected)


EXAMPLES = [(_h24("*/15 9-17 * * 1-5", 2026, 12, 19, 10, 7), (2026, 12, 21, 9, 0)),
            (_h24("0 0 13 * 5", 2026, 12, 1), (2026, 12, 4, 0, 0))]
EXAMPLE_CMP = _h24_cmp

CATEGORY = "stdlib"
ENTRY = "business_days"
PROMPT = """Implement `business_days(start: str, end: str, holidays: list[str]) -> int`.

Dates are ISO strings "YYYY-MM-DD". Count the days d with start <= d < end that fall on
Monday..Friday and are not in `holidays` (holidays may contain weekend days, duplicates or
dates outside the range; those must not change the result). Raise ValueError if end is
before start or if any date string is not a valid ISO date.

Example: business_days("2026-12-21", "2026-12-28", ["2026-12-25"]) -> 4
"""
REFERENCE = r'''
from datetime import date, timedelta

def business_days(start, end, holidays):
    s, e = date.fromisoformat(start), date.fromisoformat(end)
    hol = {date.fromisoformat(h) for h in holidays}
    if e < s:
        raise ValueError("end before start")
    full_weeks, rest = divmod((e - s).days, 7)
    count = full_weeks * 5
    for i in range(rest):
        if (s + timedelta(days=full_weeks * 7 + i)).weekday() < 5:
            count += 1
    count -= sum(1 for h in hol if s <= h < e and h.weekday() < 5)
    return count
'''


def check(f):
    from datetime import date, timedelta
    import random

    def brute(a, b, hol):
        s, e = date.fromisoformat(a), date.fromisoformat(b)
        hs = {date.fromisoformat(h) for h in hol}
        n = 0
        while s < e:
            if s.weekday() < 5 and s not in hs:
                n += 1
            s += timedelta(days=1)
        return n

    assert date(2026, 12, 21).weekday() == 0  # lunedì
    assert f("2026-12-21", "2026-12-28", []) == 5
    assert f("2026-12-21", "2026-12-28", ["2026-12-25"]) == 4
    assert f("2026-12-21", "2026-12-28", ["2026-12-25", "2026-12-25", "2026-12-26", "2027-01-01"]) == 4
    assert f("2026-12-19", "2026-12-19", []) == 0
    assert f("2026-12-19", "2026-12-21", []) == 0
    for bad in [("2026-12-28", "2026-12-21", []), ("2026-02-30", "2026-03-01", []),
                ("2026-12-01", "2026-12-31", ["2026-13-01"])]:
        try:
            f(*bad)
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {bad}")
    rng = random.Random(31)
    base = date(2026, 1, 1)
    for _ in range(200):
        a = base + timedelta(days=rng.randint(0, 400))
        b = a + timedelta(days=rng.randint(0, 40))
        hol = [(a + timedelta(days=rng.randint(-5, 45))).isoformat() for _ in range(rng.randint(0, 6))]
        assert f(a.isoformat(), b.isoformat(), hol) == brute(a.isoformat(), b.isoformat(), hol)
    assert f("1900-01-01", "2100-01-01", []) == brute("1900-01-01", "2100-01-01", [])


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [(("2026-12-21", "2026-12-28", ["2026-12-25"]), 4)]

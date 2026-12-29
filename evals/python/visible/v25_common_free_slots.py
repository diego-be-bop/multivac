CATEGORY = "stdlib"
ENTRY = "common_free_slots"
PROMPT = """Implement `common_free_slots(busy: dict[str, list[tuple[str, str]]], day: str, min_minutes: int) -> list[tuple[str, str]]`.

`busy` maps each person to their busy intervals (start, end), written "YYYY-MM-DD HH:MM",
half-open [start, end); intervals may overlap, may be unsorted, may start on a previous day or
end on a later day. Working hours are 09:00-17:00 on `day` ("YYYY-MM-DD"). Return the maximal
time ranges inside working hours on that day during which nobody is busy and that last at least
`min_minutes` minutes, as ("HH:MM", "HH:MM") pairs sorted by time. On Saturday and Sunday
return []. An interval with end <= start is ignored.

Example:
common_free_slots({"ann": [("2026-12-21 08:00", "2026-12-21 10:00")],
                   "bob": [("2026-12-21 12:00", "2026-12-21 12:30"), ("2026-12-21 16:45", "2026-12-22 09:00")]},
                  "2026-12-21", 30)
-> [("10:00", "12:00"), ("12:30", "16:45")]
"""
REFERENCE = r'''
from datetime import datetime, timedelta

def common_free_slots(busy, day, min_minutes):
    d = datetime.strptime(day, "%Y-%m-%d")
    if d.weekday() >= 5:
        return []
    ws, we = d.replace(hour=9), d.replace(hour=17)
    ivs = []
    for intervals in busy.values():
        for s, e in intervals:
            s = datetime.strptime(s, "%Y-%m-%d %H:%M")
            e = datetime.strptime(e, "%Y-%m-%d %H:%M")
            if e > s:
                ivs.append((max(s, ws), min(e, we)))
    ivs = sorted((s, e) for s, e in ivs if e > s)
    out, cur = [], ws
    for s, e in ivs + [(we, we)]:
        if s > cur and s - cur >= timedelta(minutes=min_minutes):
            out.append((cur.strftime("%H:%M"), s.strftime("%H:%M")))
        cur = max(cur, e)
    return out
'''


def check(f):
    import random
    from datetime import datetime, timedelta
    ex = f({"ann": [("2026-12-21 08:00", "2026-12-21 10:00")],
            "bob": [("2026-12-21 12:00", "2026-12-21 12:30"), ("2026-12-21 16:45", "2026-12-22 09:00")]},
           "2026-12-21", 30)
    assert [tuple(x) for x in ex] == [("10:00", "12:00"), ("12:30", "16:45")], ex
    assert list(f({}, "2026-12-19", 10)) == []
    assert [tuple(x) for x in f({}, "2026-12-18", 60)] == [("09:00", "17:00")]
    assert [tuple(x) for x in f({"a": [("2026-12-18 11:00", "2026-12-18 10:00")]}, "2026-12-18", 60)] == [("09:00", "17:00")]
    assert list(f({"a": [("2026-12-17 20:00", "2026-12-19 00:00")]}, "2026-12-18", 1)) == []

    def brute(busy, day, m):
        d = datetime.strptime(day, "%Y-%m-%d")
        if d.weekday() >= 5:
            return []
        free = []
        for i in range(9 * 60, 17 * 60):
            t = d + timedelta(minutes=i)
            ok = True
            for ivs in busy.values():
                for s, e in ivs:
                    s = datetime.strptime(s, "%Y-%m-%d %H:%M")
                    e = datetime.strptime(e, "%Y-%m-%d %H:%M")
                    if s <= t < e:
                        ok = False
            free.append(ok)
        out, i = [], 0
        while i < len(free):
            if free[i]:
                j = i
                while j < len(free) and free[j]:
                    j += 1
                if j - i >= m:
                    a, b = 9 * 60 + i, 9 * 60 + j
                    out.append((f"{a // 60:02d}:{a % 60:02d}", f"{b // 60:02d}:{b % 60:02d}"))
                i = j
            else:
                i += 1
        return out

    rng = random.Random(25)
    base = datetime(2026, 12, 14)
    for _ in range(120):
        day = base + timedelta(days=rng.randint(0, 6))
        busy = {}
        for p in range(rng.randint(0, 3)):
            ivs = []
            for _ in range(rng.randint(0, 4)):
                s = day + timedelta(minutes=rng.randint(-300, 24 * 60))
                e = s + timedelta(minutes=rng.randint(-30, 240))
                ivs.append((s.strftime("%Y-%m-%d %H:%M"), e.strftime("%Y-%m-%d %H:%M")))
            busy[f"p{p}"] = ivs
        m = rng.choice([1, 15, 30, 60])
        ds = day.strftime("%Y-%m-%d")
        assert [tuple(x) for x in f(busy, ds, m)] == brute(busy, ds, m), (busy, ds, m)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (({"ann": [("2026-12-21 08:00", "2026-12-21 10:00")],
       "bob": [("2026-12-21 12:00", "2026-12-21 12:30"), ("2026-12-21 16:45", "2026-12-22 09:00")]},
      "2026-12-21", 30),
     [("10:00", "12:00"), ("12:30", "16:45")]),
]

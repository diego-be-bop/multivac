CATEGORY = "data"
LIBS = ["pandas"]
ENTRY = "sessionize"
PROMPT = """Implement `sessionize(events: pandas.DataFrame, gap_minutes: int = 30) -> pandas.DataFrame` using pandas.

`events` has columns "user" (str) and "ts" (timestamps as strings "YYYY-MM-DD HH:MM:SS",
unsorted). For each user, sort the events by time; a new session starts at the user's first
event and whenever the time since the previous event of the same user is strictly greater than
gap_minutes. Return one row per session with columns ["user", "session", "start", "end",
"n_events"]: session is numbered 1, 2, 3... per user in time order, start/end are the times of
the first/last event (pandas Timestamps, dtype datetime64), n_events is an int. Sort by user,
then session, with a fresh RangeIndex. An empty input gives an empty DataFrame with those columns.

Example: user "u" at 10:00, 10:20, 11:00 with gap 30 -> sessions (1, 10:00, 10:20, 2) and
(2, 11:00, 11:00, 1).
"""
REFERENCE = r'''
import pandas as pd

def sessionize(events, gap_minutes=30):
    cols = ["user", "session", "start", "end", "n_events"]
    if len(events) == 0:
        return pd.DataFrame(columns=cols)
    df = events.assign(ts=pd.to_datetime(events["ts"])).sort_values(["user", "ts"], kind="stable")
    gap = df.groupby("user")["ts"].diff() > pd.Timedelta(minutes=gap_minutes)
    first = df["user"].ne(df["user"].shift())
    df["session"] = (gap | first).astype(int).groupby(df["user"]).cumsum()
    out = (df.groupby(["user", "session"])["ts"]
             .agg(start="min", end="max", n_events="size").reset_index())
    out["n_events"] = out["n_events"].astype(int)
    return out[cols].sort_values(["user", "session"]).reset_index(drop=True)
'''


def check(f):
    import random
    from datetime import datetime, timedelta
    import pandas as pd

    def run(rows, gap=30):
        df = pd.DataFrame(rows, columns=["user", "ts"])
        out = f(df, gap) if gap != 30 else f(df)
        assert isinstance(out, pd.DataFrame)
        assert list(out.columns) == ["user", "session", "start", "end", "n_events"], list(out.columns)
        if len(out):
            assert list(out.index) == list(range(len(out)))
            assert pd.api.types.is_datetime64_any_dtype(out["start"]), "start must be datetime64"
        return [(u, int(s), pd.Timestamp(a), pd.Timestamp(b), int(n)) for u, s, a, b, n in out.itertuples(index=False)]

    T = pd.Timestamp
    assert run([("u", "2026-12-01 10:00:00"), ("u", "2026-12-01 11:00:00"), ("u", "2026-12-01 10:20:00")]) == [
        ("u", 1, T("2026-12-01 10:00"), T("2026-12-01 10:20"), 2), ("u", 2, T("2026-12-01 11:00"), T("2026-12-01 11:00"), 1)]
    assert run([]) == []
    assert len(run([("a", "2026-12-01 10:00:00"), ("a", "2026-12-01 10:30:00")])) == 1, "exactly the gap is the same session"

    def brute(rows, gap):
        out = []
        for u in sorted({r[0] for r in rows}):
            ts = sorted(datetime.strptime(t, "%Y-%m-%d %H:%M:%S") for uu, t in rows if uu == u)
            sess = [[ts[0]]]
            for t in ts[1:]:
                if t - sess[-1][-1] > timedelta(minutes=gap):
                    sess.append([t])
                else:
                    sess[-1].append(t)
            out += [(u, i + 1, T(s[0]), T(s[-1]), len(s)) for i, s in enumerate(sess)]
        return out

    rng = random.Random(28)
    base = datetime(2026, 12, 1, 8)
    for _ in range(60):
        rows = [(rng.choice(["ann", "bob", "cy"]),
                 (base + timedelta(seconds=rng.randint(0, 6 * 3600))).strftime("%Y-%m-%d %H:%M:%S"))
                for _ in range(rng.randint(1, 25))]
        gap = rng.choice([10, 30, 45])
        assert run(rows, gap) == brute(rows, gap), (rows, gap)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
def _v28_args():
    import pandas as pd
    # the prompt gives only the times: the date is arbitrary
    return (pd.DataFrame({"user": ["u", "u", "u"],
                          "ts": ["2026-12-01 10:00:00", "2026-12-01 10:20:00", "2026-12-01 11:00:00"]}), 30)


EXAMPLES = [(_v28_args, {"user": ["u", "u"], "session": [1, 2],
                         "start": ["2026-12-01 10:00:00", "2026-12-01 11:00:00"],
                         "end": ["2026-12-01 10:20:00", "2026-12-01 11:00:00"],
                         "n_events": [2, 1]})]
EXAMPLE_CMP = "frame"

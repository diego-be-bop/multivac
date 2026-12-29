CATEGORY = "data"
LIBS = ["pandas"]
ENTRY = "attach_quotes"
PROMPT = """Implement `attach_quotes(trades: pandas.DataFrame, quotes: pandas.DataFrame, tolerance_s: int) -> pandas.DataFrame` using pandas.

`trades` has columns "time" (datetime64), "symbol" (str), "qty" (int); `quotes` has columns
"time" (datetime64), "symbol" (str), "bid" (float), "ask" (float). Neither is sorted. For each
trade attach the most recent quote of the SAME symbol whose time is <= the trade time and at
most tolerance_s seconds earlier; if there is none, bid and ask are NaN. If several quotes of a
symbol share the same time, use the one that appears last in `quotes`. Return a DataFrame with
columns ["time", "symbol", "qty", "bid", "ask", "mid"] where mid = (bid + ask) / 2, with one row
per trade in the ORIGINAL order of `trades` and a fresh RangeIndex.

Example: quote AAA at 10:00:00 (bid 1, ask 3); trades AAA at 10:00:04 and 10:00:20 with
tolerance 10 -> mid 2.0 for the first trade, NaN for the second.
"""
REFERENCE = r'''
import pandas as pd

def attach_quotes(trades, quotes, tolerance_s):
    t = trades.reset_index(drop=True).assign(_order=range(len(trades)))
    q = quotes.reset_index(drop=True).assign(_q=range(len(quotes)))
    q = q.sort_values(["time", "_q"], kind="stable").drop_duplicates(["time", "symbol"], keep="last")
    m = pd.merge_asof(t.sort_values("time", kind="stable"), q[["time", "symbol", "bid", "ask"]],
                      on="time", by="symbol", direction="backward",
                      tolerance=pd.Timedelta(seconds=tolerance_s))
    m = m.sort_values("_order").reset_index(drop=True)
    m["mid"] = (m["bid"] + m["ask"]) / 2
    return m[["time", "symbol", "qty", "bid", "ask", "mid"]]
'''


def check(f):
    import math
    import random
    import pandas as pd
    T = pd.Timestamp

    def run(trades, quotes, tol):
        tr = pd.DataFrame(trades, columns=["time", "symbol", "qty"])
        qu = pd.DataFrame(quotes, columns=["time", "symbol", "bid", "ask"])
        tr["time"] = pd.to_datetime(tr["time"])
        qu["time"] = pd.to_datetime(qu["time"])
        tr["qty"] = tr["qty"].astype(int)
        qu[["bid", "ask"]] = qu[["bid", "ask"]].astype(float)
        snap_t, snap_q = tr.copy(), qu.copy()
        out = f(tr, qu, tol)
        pd.testing.assert_frame_equal(tr, snap_t)
        pd.testing.assert_frame_equal(qu, snap_q)
        assert list(out.columns) == ["time", "symbol", "qty", "bid", "ask", "mid"], list(out.columns)
        assert list(out.index) == list(range(len(out)))
        return [(T(a), s, int(q), b, k, m) for a, s, q, b, k, m in out.itertuples(index=False)]

    def same(r1, r2):
        def eq(x, y):
            if isinstance(x, float) or isinstance(y, float):
                return (math.isnan(x) and math.isnan(y)) or abs(x - y) < 1e-9
            return x == y
        return len(r1) == len(r2) and all(all(eq(a, b) for a, b in zip(x, y)) for x, y in zip(r1, r2))

    got = run([("2026-12-01 10:00:04", "AAA", 5), ("2026-12-01 10:00:20", "AAA", 1)],
              [("2026-12-01 10:00:00", "AAA", 1.0, 3.0)], 10)
    assert got[0][5] == 2.0 and math.isnan(got[1][5]), got

    def brute(trades, quotes, tol):
        out = []
        for ts, sym, qty in trades:
            ts = T(ts)
            best = None
            for i, (qt, qs, b, a) in enumerate(quotes):
                qt = T(qt)
                if qs == sym and qt <= ts and (ts - qt).total_seconds() <= tol:
                    if best is None or (qt, i) >= (best[0], best[1]):
                        best = (qt, i, b, a)
            if best:
                out.append((ts, sym, qty, best[2], best[3], (best[2] + best[3]) / 2))
            else:
                out.append((ts, sym, qty, float("nan"), float("nan"), float("nan")))
        return out

    rng = random.Random(128)
    base = T("2026-12-01 10:00:00")
    for _ in range(60):
        quotes = [(str(base + pd.Timedelta(seconds=rng.randint(0, 60))), rng.choice(["AAA", "BBB"]),
                   float(rng.randint(90, 100)), float(rng.randint(100, 110))) for _ in range(rng.randint(0, 12))]
        trades = [(str(base + pd.Timedelta(seconds=rng.randint(0, 70))), rng.choice(["AAA", "BBB", "CCC"]),
                   rng.randint(1, 9)) for _ in range(rng.randint(1, 12))]
        tol = rng.choice([0, 5, 15, 60])
        if not quotes:
            quotes = [(str(base), "ZZZ", 1.0, 2.0)]
        assert same(run(trades, quotes, tol), brute(trades, quotes, tol)), (trades, quotes, tol)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
def _h28_args():
    import pandas as pd
    # the prompt gives only times, symbols, prices and the tolerance: date and qty are arbitrary
    t = lambda s: pd.Timestamp("2026-12-01 " + s)
    trades = pd.DataFrame({"time": [t("10:00:04"), t("10:00:20")], "symbol": ["AAA", "AAA"], "qty": [1, 1]})
    quotes = pd.DataFrame({"time": [t("10:00:00")], "symbol": ["AAA"], "bid": [1.0], "ask": [3.0]})
    return (trades, quotes, 10)


_NAN = float("nan")
EXAMPLES = [(_h28_args, {"time": ["2026-12-01 10:00:04", "2026-12-01 10:00:20"], "symbol": ["AAA", "AAA"],
                         "qty": [1, 1], "bid": [1.0, _NAN], "ask": [3.0, _NAN], "mid": [2.0, _NAN]})]
EXAMPLE_CMP = "frame"

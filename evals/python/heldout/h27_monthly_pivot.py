CATEGORY = "data"
LIBS = ["pandas"]
ENTRY = "monthly_pivot"
PROMPT = """Implement `monthly_pivot(tx: pandas.DataFrame) -> pandas.DataFrame` using pandas.

`tx` has columns "date" (strings "YYYY-MM-DD"), "category" (str) and "amount" (float).
Return a DataFrame with one row per calendar month from the month of the earliest date to the
month of the latest date INCLUDED, even months without transactions. The index contains month
labels as strings "YYYY-MM" (index name "month"), sorted ascending. There is one column per
category (sorted alphabetically) holding the sum of amounts in that month (0.0 when none),
followed by a last column "total" with the row sum. All values are floats. An empty input
returns an empty DataFrame with a column "total" only. Do not modify `tx`.

Example: rows (2026-01-15, food, 10), (2026-03-02, rent, 500), (2026-01-20, food, 5) give
months 2026-01, 2026-02, 2026-03 with food [15, 0, 0], rent [0, 0, 500], total [15, 0, 500].
"""
REFERENCE = r'''
import pandas as pd

def monthly_pivot(tx):
    if len(tx) == 0:
        return pd.DataFrame(columns=["total"], dtype=float).rename_axis("month")
    df = tx.assign(month=pd.to_datetime(tx["date"]).dt.to_period("M"))
    p = df.pivot_table(index="month", columns="category", values="amount", aggfunc="sum", fill_value=0.0)
    months = pd.period_range(df["month"].min(), df["month"].max(), freq="M")
    p = p.reindex(months, fill_value=0.0)
    p = p[sorted(p.columns)].astype(float)
    p["total"] = p.sum(axis=1)
    p.index = p.index.strftime("%Y-%m")
    p.index.name = "month"
    p.columns.name = None
    return p
'''


def check(f):
    import random
    import pandas as pd

    def run(rows):
        df = pd.DataFrame(rows, columns=["date", "category", "amount"])
        snap = df.copy()
        out = f(df)
        pd.testing.assert_frame_equal(df, snap)
        assert isinstance(out, pd.DataFrame)
        assert out.index.name == "month", out.index.name
        assert list(out.columns)[-1] == "total"
        return [str(i) for i in out.index], list(out.columns), [[round(float(v), 6) for v in row] for row in out.to_numpy()]

    idx, cols, vals = run([("2026-01-15", "food", 10.0), ("2026-03-02", "rent", 500.0), ("2026-01-20", "food", 5.0)])
    assert idx == ["2026-01", "2026-02", "2026-03"] and cols == ["food", "rent", "total"], (idx, cols)
    assert vals == [[15.0, 0.0, 15.0], [0.0, 0.0, 0.0], [0.0, 500.0, 500.0]], vals
    idx, cols, vals = run([])
    assert idx == [] and cols == ["total"]

    def brute(rows):
        months = sorted({d[:7] for d, _, _ in rows})
        y0, m0 = map(int, months[0].split("-"))
        y1, m1 = map(int, months[-1].split("-"))
        allm = []
        y, m = y0, m0
        while (y, m) <= (y1, m1):
            allm.append(f"{y}-{m:02d}")
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        cats = sorted({c for _, c, _ in rows})
        vals = []
        for mm in allm:
            row = [round(sum(a for d, c, a in rows if d[:7] == mm and c == cat), 6) for cat in cats]
            vals.append(row + [round(sum(row), 6)])
        return allm, cats + ["total"], vals

    rng = random.Random(127)
    for _ in range(60):
        rows = [(f"{rng.choice([2025, 2026])}-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}",
                 rng.choice(["food", "rent", "fun", "car"]), float(rng.randint(-50, 500)))
                for _ in range(rng.randint(1, 20))]
        got = run(rows)
        exp = brute(rows)
        assert got[0] == exp[0] and got[1] == exp[1], (rows, got[:2], exp[:2])
        assert all(abs(a - b) < 1e-6 for r1, r2 in zip(got[2], exp[2]) for a, b in zip(r1, r2)), rows


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
def _h27_args():
    import pandas as pd
    return (pd.DataFrame({"date": ["2026-01-15", "2026-03-02", "2026-01-20"],
                          "category": ["food", "rent", "food"], "amount": [10.0, 500.0, 5.0]}),)


EXAMPLES = [(_h27_args, {"__index__": ["2026-01", "2026-02", "2026-03"],
                         "food": [15.0, 0.0, 0.0], "rent": [0.0, 0.0, 500.0], "total": [15.0, 0.0, 500.0]})]
EXAMPLE_CMP = "frame"

CATEGORY = "data"
LIBS = ["pandas"]
ENTRY = "top_products"
PROMPT = """Implement `top_products(sales: pandas.DataFrame, n: int) -> pandas.DataFrame` using pandas.

`sales` has columns "region" (str), "product" (str) and "amount" (float; may contain NaN,
which counts as 0). For every region, compute the total amount per product and keep the n
products with the largest total; ties are broken by product name in ascending order.
Return a DataFrame with exactly the columns ["region", "product", "total"], sorted by region
ascending, then total descending, then product ascending, with a fresh RangeIndex (0, 1, 2...).
Regions with fewer than n products keep all of them. Do not modify `sales`.

Example: for rows (N, a, 5), (N, b, 7), (N, a, 3), (S, c, 1) and n=1 the result is
region=["N", "S"], product=["a", "c"], total=[8.0, 1.0].
"""
REFERENCE = r'''
import pandas as pd

def top_products(sales, n):
    df = sales.assign(amount=sales["amount"].fillna(0))
    tot = df.groupby(["region", "product"], as_index=False)["amount"].sum()
    tot = tot.rename(columns={"amount": "total"})
    tot = tot.sort_values(["region", "total", "product"], ascending=[True, False, True])
    return tot.groupby("region").head(n).reset_index(drop=True)[["region", "product", "total"]]
'''


def check(f):
    import random
    import numpy as np
    import pandas as pd

    def run(df, n):
        snap = df.copy()
        out = f(df, n)
        pd.testing.assert_frame_equal(df, snap)
        assert isinstance(out, pd.DataFrame)
        assert list(out.columns) == ["region", "product", "total"], list(out.columns)
        assert list(out.index) == list(range(len(out))), "index must be 0..k-1"
        return [(r, p, round(float(t), 6)) for r, p, t in out.itertuples(index=False)]

    ex = pd.DataFrame({"region": ["N", "N", "N", "S"], "product": ["a", "b", "a", "c"], "amount": [5, 7, 3, 1.0]})
    assert run(ex, 1) == [("N", "a", 8.0), ("S", "c", 1.0)]
    assert run(ex, 5) == [("N", "a", 8.0), ("N", "b", 7.0), ("S", "c", 1.0)]

    def brute(rows, n):
        tot = {}
        for r, p, a in rows:
            tot[(r, p)] = tot.get((r, p), 0.0) + (0.0 if a != a else a)
        out = []
        for r in sorted({k[0] for k in tot}):
            items = sorted(((p, t) for (rr, p), t in tot.items() if rr == r), key=lambda x: (-x[1], x[0]))
            out += [(r, p, round(t, 6)) for p, t in items[:n]]
        return out

    rng = random.Random(27)
    for _ in range(60):
        rows = [(rng.choice("NSEW"), rng.choice(["x", "y", "z", "w", "v"]),
                 rng.choice([float(rng.randint(0, 9)), float("nan")])) for _ in range(rng.randint(1, 30))]
        df = pd.DataFrame(rows, columns=["region", "product", "amount"])
        n = rng.randint(1, 4)
        assert run(df, n) == brute(rows, n), (rows, n)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
def _v27_args():
    import pandas as pd
    return (pd.DataFrame({"region": ["N", "N", "N", "S"], "product": ["a", "b", "a", "c"],
                          "amount": [5.0, 7.0, 3.0, 1.0]}), 1)


EXAMPLES = [(_v27_args, {"region": ["N", "S"], "product": ["a", "c"], "total": [8.0, 1.0]})]
EXAMPLE_CMP = "frame"

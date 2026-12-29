CATEGORY = "stdlib"
ENTRY = "invoice_totals"
PROMPT = """Implement `invoice_totals(csv_text: str) -> dict[str, str]`.

`csv_text` is CSV (comma-separated, double-quote quoting as produced by Python's csv module)
with the header line "customer,item,qty,unit_price" followed by data rows. Fields may be
quoted and contain commas. For every row:
- customer is stripped of surrounding spaces; rows with an empty customer are skipped;
- qty is an integer (possibly with surrounding spaces);
- unit_price is a decimal number that may use "," as thousands separator ("1,234.50") and may
  have any number of decimals.
The total of a customer is the exact sum of qty * unit_price over its rows, rounded at the end
to 2 decimals with ROUND_HALF_UP. Return a dict customer -> total formatted with exactly two
decimals (e.g. "1234.50", "-3.00"). A missing column, a bad header, or a value that cannot be
parsed raises ValueError. Use exact decimal arithmetic: binary floats give wrong results here.

Example:
invoice_totals('customer,item,qty,unit_price\\n"Rossi, Ltd",pen,3,"1,000.005"\\nBianchi,ink,1,0.125\\n')
-> {"Rossi, Ltd": "3000.02", "Bianchi": "0.13"}
"""
REFERENCE = r'''
import csv
import io
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

def invoice_totals(csv_text):
    rows = csv.reader(io.StringIO(csv_text))
    header = next(rows, None)
    if header is None or [h.strip() for h in header] != ["customer", "item", "qty", "unit_price"]:
        raise ValueError("bad header")
    totals = {}
    for row in rows:
        if not row:
            continue
        if len(row) != 4:
            raise ValueError(row)
        cust = row[0].strip()
        if not cust:
            continue
        try:
            qty = int(row[2].strip())
            price = Decimal(row[3].strip().replace(",", ""))
        except (ValueError, InvalidOperation):
            raise ValueError(row) from None
        if not price.is_finite():
            raise ValueError(row)
        totals[cust] = totals.get(cust, Decimal(0)) + qty * price
    return {c: str(t.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) for c, t in totals.items()}
'''


def check(f):
    import csv
    import io
    import random
    from fractions import Fraction
    ex = f('customer,item,qty,unit_price\n"Rossi, Ltd",pen,3,"1,000.005"\nBianchi,ink,1,0.125\n')
    assert ex == {"Rossi, Ltd": "3000.02", "Bianchi": "0.13"}, ex
    assert f("customer,item,qty,unit_price\n") == {}
    assert f("customer,item,qty,unit_price\n x ,a, 2 ,1.005\n,skip,1,1\nx,b,-1,0.01\n") == {"x": "2.00"}
    assert f("customer,item,qty,unit_price\nr,a,1,-3\n") == {"r": "-3.00"}
    for bad in ["cust,item,qty,price\nx,a,1,1\n", "customer,item,qty,unit_price\nx,a,1\n",
                "customer,item,qty,unit_price\nx,a,one,1\n", "customer,item,qty,unit_price\nx,a,1,abc\n",
                "customer,item,qty,unit_price\nx,a,1.5,1\n", ""]:
        try:
            f(bad)
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {bad!r}")

    def half_up(fr):
        cents = fr * 100
        n = int(abs(cents) + Fraction(1, 2))
        n = n if cents >= 0 else -n
        s = "-" if n < 0 else ""
        n = abs(n)
        return f"{s}{n // 100}.{n % 100:02d}"

    rng = random.Random(125)
    for _ in range(150):
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(["customer", "item", "qty", "unit_price"])
        exp = {}
        for _ in range(rng.randint(0, 12)):
            cust = rng.choice(["Acme", "Rossi, Ltd", 'Q "uote"', "Zed"])
            qty = rng.randint(-3, 50)
            units = rng.randint(0, 2_000_000)
            dec = rng.choice([2, 3, 4])
            text = f"{units // 10 ** dec}.{units % 10 ** dec:0{dec}d}"
            if rng.random() < 0.5 and units // 10 ** dec >= 1000:
                text = f"{units // 10 ** dec:,}.{units % 10 ** dec:0{dec}d}"
            w.writerow([cust, "item", qty, text])
            exp[cust] = exp.get(cust, Fraction(0)) + qty * Fraction(units, 10 ** dec)
        got = f(buf.getvalue())
        assert got == {c: half_up(v) for c, v in exp.items()}, (buf.getvalue(), got)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (('customer,item,qty,unit_price\n"Rossi, Ltd",pen,3,"1,000.005"\nBianchi,ink,1,0.125\n',),
     {"Rossi, Ltd": "3000.02", "Bianchi": "0.13"}),
]

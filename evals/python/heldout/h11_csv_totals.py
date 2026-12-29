CATEGORY = "stdlib"
ENTRY = "csv_totals"
PROMPT = """Implement `csv_totals(csv_text: str) -> dict[str, str]`.

`csv_text` is CSV with a header row that contains at least the columns `name` and `amount`
(in any order, possibly with other columns to ignore). Values may be quoted and quoted
names may contain commas. Strip surrounding whitespace from names and amounts and skip
rows whose amount is empty. Sum the amounts per name EXACTLY (no floating point errors)
and return a dict mapping each name to its total formatted with exactly two decimals,
rounding half away from zero (e.g. 1.125 -> "1.13", -1.125 -> "-1.13").

Example:
csv_totals('name,amount\\nAnna,0.1\\nAnna,0.2\\n"Rossi, Mario",5\\n')
-> {"Anna": "0.30", "Rossi, Mario": "5.00"}
"""
REFERENCE = r'''
import csv
import io
from decimal import Decimal, ROUND_HALF_UP

def csv_totals(csv_text):
    totals = {}
    for row in csv.DictReader(io.StringIO(csv_text)):
        amount = (row.get("amount") or "").strip()
        if not amount:
            continue
        name = (row.get("name") or "").strip()
        totals[name] = totals.get(name, Decimal(0)) + Decimal(amount)
    return {k: str(v.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)) for k, v in totals.items()}
'''


def check(f):
    assert f('name,amount\nAnna,0.1\nAnna,0.2\n"Rossi, Mario",5\n') == {"Anna": "0.30", "Rossi, Mario": "5.00"}
    assert f("name,amount\n") == {}
    assert f("amount,name,note\n2.675,Bea,x\n1.125,Carlo,y\n-1.125,Dario,z\n") == \
        {"Bea": "2.68", "Carlo": "1.13", "Dario": "-1.13"}
    assert f("name,amount\n Ugo , 1.10 \nUgo,\nUgo,  \nUgo,2\n") == {"Ugo": "3.10"}
    rows = "".join("Zoe,0.01\n" for _ in range(1000))
    assert f("name,amount\n" + rows) == {"Zoe": "10.00"}
    assert f('id,name,amount\n1,"A, ""B""",3\n2,"A, ""B""",4.5\n') == {'A, "B"': "7.50"}


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (('name,amount\nAnna,0.1\nAnna,0.2\n"Rossi, Mario",5\n',), {"Anna": "0.30", "Rossi, Mario": "5.00"}),
]

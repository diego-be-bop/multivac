"""Misura (b) dell'estrattore (docs/gold-engine.md, §5.1): gli esempi estratti dal PROMPT
confrontati con gli EXAMPLES scritti a mano. Soglia: 0 esempi sbagliati, >= 90% ritrovati.

Si conta solo sugli esempi in sintassi formale. Esercizi esclusi, con il motivo (revisione di
Easy): esempi presi dalla prosa, risultati non letterali o confronti su misura.
L'estrattore si tara sui visibili; gli held-out servono solo alla misura.

Uso:
    python scripts/measure_extract.py --split visible [-v]
"""
import argparse
import importlib.util
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gold import extract  # noqa: E402

EXCLUDED = {
    "h07_roman_strict": "esempi presi dalla prosa",
    "v24_merge_unique": "risultato iteratore, confronto 'list'",
    "v26_rolling_zscore": "risultato con '...'",
    "v27_top_products_per_region": "DataFrame",
    "v28_sessionize": "DataFrame",
    "h27_monthly_pivot": "DataFrame",
    "h28_dedupe_latest": "DataFrame",
    "v30_knn_best_k": "confronto su misura",
    "h20_line_diff": "confronto su misura",
    "h24_cron_next": "confronto su misura",
    "v21_debug_rle_decode": "esempi presi dalla prosa",
    "v23_debug_insert_interval": "esempi presi dalla prosa",
}
# esercizi in cui solo una parte degli EXAMPLES è in sintassi formale: si contano solo quelli
FORMAL_ONLY = {"v18_eval_expression": 2}   # gli altri 8 vengono dalla prosa (-2**2 == -4, ...)


def load(p: Path):
    s = importlib.util.spec_from_file_location(p.stem, p)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def norm(x):
    if hasattr(x, "tolist"):
        return norm(x.tolist())
    if isinstance(x, (list, tuple)):
        return [norm(v) for v in x]
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    return x


def same(a, b, tol):
    if isinstance(a, type) or isinstance(b, type):
        return a is b
    if isinstance(a, float) or isinstance(b, float):
        if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (a, b)):
            return False
        if math.isnan(a) or math.isnan(b):
            return math.isnan(a) and math.isnan(b)
        return abs(a - b) <= (tol or 1e-9)
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y, tol) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(a[k], b[k], tol) for k in a)
    return type(a) is type(b) and a == b


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", choices=["visible", "heldout", "all"], default="visible")
    ap.add_argument("-v", action="store_true")
    a = ap.parse_args()
    splits = ["visible", "heldout"] if a.split == "all" else [a.split]
    tot_hand = tot_found = tot_wrong = 0
    for split in splits:
        for p in sorted((ROOT / "evals/python" / split).glob("*.py")):
            t = load(p)
            ex = extract.extract(t.PROMPT)
            hand = [(norm(args), exp) for args, exp in t.EXAMPLES if not callable(args)]
            n_formal = FORMAL_ONLY.get(p.stem)
            if p.stem in EXCLUDED or len(hand) != len(t.EXAMPLES):
                if a.v:
                    print(f"   escluso {p.stem}: {EXCLUDED.get(p.stem, 'argomenti costruiti da funzione')}"
                          f" (estratti {len(ex.examples)})")
                continue
            got = [(norm(args), exp if isinstance(exp, type) else norm(exp), tol)
                   for args, exp, tol in ex.examples]
            hand_n = [(args, exp if isinstance(exp, type) else norm(exp)) for args, exp in hand]
            found = sum(any(same(ga, ha, None) and same(ge, he, tol) for ga, ge, tol in got)
                        for ha, he in hand_n)
            wrong = [g for g in got if not any(same(g[0], ha, None) and same(g[1], he, g[2])
                                                for ha, he in hand_n)]
            if n_formal is not None:                      # i formali sono i primi n
                found = sum(any(same(ga, ha, None) and same(ge, he, tol) for ga, ge, tol in got)
                            for ha, he in hand_n[:n_formal])
                hand_n = hand_n[:n_formal]
            tot_hand += len(hand_n)
            tot_found += found
            tot_wrong += len(wrong)
            flag = "" if found == len(hand_n) and not wrong else "  <--"
            if a.v or flag:
                print(f"{p.stem:34} a mano {len(hand_n):2}  ritrovati {found:2}  sbagliati {len(wrong)}"
                      f"  entry={ex.entry} {flag}")
                for w in wrong:
                    print(f"      sbagliato: {w[0]!r} -> {w[1]!r}")
                for s in ex.skipped[:4]:
                    print(f"      scartato: {s}")
    pct = 100 * tot_found / tot_hand if tot_hand else 0
    print(f"\nTotale: esempi a mano {tot_hand}, ritrovati {tot_found} ({pct:.0f}%), sbagliati {tot_wrong}")
    ok = tot_wrong == 0 and pct >= 90
    print("Soglia (0 sbagliati, >= 90% ritrovati):", "SUPERATA" if ok else "NON superata")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

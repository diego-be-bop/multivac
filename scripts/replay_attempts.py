"""Ripasso delle generazioni salvate (docs/gold-engine.md, §12.1 e §5.1a).

Le risposte di MiniCPM5 salvate da run_attempts.py vengono rivalutate senza rigenerarle: gratis
e deterministico. Si ricalcola l'esito sugli esempi di ogni tentativo e si rifà S2.

Modalità (--mode):
  bench    impostazioni delle misure: blocco più lungo, niente preludio, esecuzione come in
           run_eval.py, soglia di tempo sull'inizio dell'ultimo tentativo. Deve ridare gli stessi
           esiti tentativo per tentativo e 14/30 (visibili), 8/30 (held-out).
  engine   impostazioni del motore: blocco che definisce la funzione (tutti i blocchi senza
           esempi), preludio typing, esecuzione protetta (Job Object, stdin chiuso, ambiente
           ripulito), soglia di tempo sulla fine. Si riportano le decisioni che cambiano.
--examples hand (EXAMPLES scritti a mano) | extracted (estratti dal PROMPT, gold/extract.py)

"Falso negativo nuovo" = tentativo che passava con il riferimento (bench + hand) e ora no;
"falso positivo nuovo" = tentativo che non passava e ora passa. Negli held-out sono salvati
solo i tentativi usati da S2: se il nuovo S2 ne chiede uno mai generato, il caso è "non
riproducibile" (non si ricostruisce).

Uso:
    python scripts/replay_attempts.py --mode bench --examples hand
"""
import argparse
import json
import re
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))
from gold import config as C  # noqa: E402
from gold import verify as V  # noqa: E402

FILES = {
    "visible": ROOT / "evals/results/attempts/2026-12-20_MiniCPM5-2B-Q4_K_M_visible.json",
    "heldout": ROOT / "evals/results/attempts/2026-12-20_MiniCPM5-2B-Q4_K_M_heldout_S2.json",
}
FRESH = re.compile(r"^a(\d+)$")


def load_task(path: Path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def spec_for(task_path: Path, examples: str, tmp: Path):
    """Percorso del modulo specifica da dare all'harness e nome della funzione cercata."""
    t = load_task(task_path)
    if examples == "hand":
        return task_path, t.ENTRY, bool(t.EXAMPLES)
    from gold import extract
    ex = extract.extract(t.PROMPT)
    p = tmp / f"spec_{task_path.stem}.py"
    p.write_text(extract.spec_module(ex), encoding="utf-8")
    return p, ex.entry, bool(ex.examples)


def judge(spec_path, entry, has_examples, response, mode):
    if mode == "bench":
        code = V.longest_block(response)
        if not code:
            return False
        return V.run_examples(spec_path, code, safe=False)[0]
    code = V.block_defining(response, entry) if has_examples else V.all_blocks(response)
    if not code:
        return False
    return V.run_examples(spec_path, C.PRELUDE + code, safe=True)[0]


def s2(attempts, ok, budget, rule):
    """S2 sui tentativi freschi. attempts: {i: step salvato}; ok: {i: esito sugli esempi}.
    Ritorna (risolto, dichiarato, tempo, percorso, riproducibile)."""
    t, path, last, durs = 0.0, [], None, []
    for i in range(1, C.K + 1):
        if rule == "start" and t >= budget:
            break
        if rule == "end" and durs and t + sum(durs) / len(durs) > budget:
            break
        if i not in attempts:
            return None, None, t, path + [f"a{i}?"], False
        s = attempts[i]
        truncated = rule == "end" and t + s["time_s"] > budget   # max_tokens limitato al tempo
        t += min(s["time_s"], max(budget - t, 0)) if rule == "end" else s["time_s"]
        durs.append(s["time_s"])
        path.append(s["label"])
        last = (s, ok[i] and not truncated)
        if ok[i] and not truncated:
            break
    s, claimed = last
    if rule == "start" or claimed:
        return s["hidden_ok"], claimed, round(t, 1), path, True
    # motore: se nessuno passa si mostra il primo tentativo (§6.1), se non era troncato
    first_ok = attempts[1]["hidden_ok"] and attempts[1]["time_s"] <= budget
    return first_ok, False, round(t, 1), path, True


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mode", choices=["bench", "engine"], default="bench")
    ap.add_argument("--examples", choices=["hand", "extracted"], default="hand")
    ap.add_argument("--split", choices=["visible", "heldout", "all"], default="all")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--out", help="JSON con il dettaglio per tentativo")
    a = ap.parse_args()
    rule = "start" if a.mode == "bench" else "end"
    splits = ["visible", "heldout"] if a.split == "all" else [a.split]
    report = {"mode": a.mode, "examples": a.examples, "splits": {}}
    with tempfile.TemporaryDirectory(prefix="multivac-replay-") as tmp:
        for split in splits:
            d = json.loads(FILES[split].read_text(encoding="utf-8"))
            jobs, rows = [], []
            for r in d["rows"]:
                tp = ROOT / "evals" / "python" / (r["task"] + ".py")
                spec, entry, has_ex = spec_for(tp, a.examples, Path(tmp))
                steps = r["attempts"] + [s for ch in (r.get("chains") or {}).values() for s in ch]
                rows.append((r, steps))
                jobs += [(r["task"], s, spec, entry, has_ex) for s in steps]
            with ThreadPoolExecutor(a.workers) as pool:
                res = list(pool.map(lambda j: judge(j[2], j[3], j[4], j[1]["response"], a.mode), jobs))
            new = {(j[0], j[1]["label"]): ok for j, ok in zip(jobs, res)}
            fn = [(t, l) for (t, l), ok in new.items() if not ok and
                  next(s for r, st in rows if r["task"] == t for s in st if s["label"] == l)["examples_ok"]]
            fp = [(t, l) for (t, l), ok in new.items() if ok and not
                  next(s for r, st in rows if r["task"] == t for s in st if s["label"] == l)["examples_ok"]]
            solved = claimed = unrepro = 0
            per_task, changed = [], []
            for r, steps in rows:
                fresh = {int(FRESH.match(s["label"]).group(1)): s for s in r["attempts"] if FRESH.match(s["label"])}
                ok = {i: new[(r["task"], s["label"])] for i, s in fresh.items()}
                sol, cl, t, path, rep = s2(fresh, ok, C.BUDGET_S, rule)
                if not rep:
                    unrepro += 1
                solved += bool(sol)
                claimed += bool(cl)
                old = r["strategies"]["S2"]
                if (bool(sol), path) != (old["solved"], old["path"]):
                    changed.append({"task": r["task"], "old": [old["solved"], old["path"], old["time_s"]],
                                    "new": [sol, path, t], "reproducible": rep})
                per_task.append({"task": r["task"], "solved": sol, "claimed": cl, "time_s": t, "path": path})
            old_solved = sum(r["strategies"]["S2"]["solved"] for r, _ in rows)
            rep = {"steps": len(jobs), "new_false_negatives": fn, "new_false_positives": fp,
                   "s2_solved": solved, "s2_claimed": claimed, "s2_solved_saved": old_solved,
                   "unreproducible": unrepro, "s2_changed": changed, "tasks": per_task}
            report["splits"][split] = rep
            print(f"== {split}: {len(jobs)} passi rivalutati · esiti cambiati: {len(fn)} falsi negativi nuovi, "
                  f"{len(fp)} falsi positivi nuovi · S2 {solved}/{len(rows)} (salvato {old_solved}/{len(rows)})"
                  f" · non riproducibili {unrepro}")
            for t, l in fn:
                print(f"   FN nuovo  {t} {l}")
            for t, l in fp:
                print(f"   FP nuovo  {t} {l}")
            for c in changed:
                print(f"   S2 cambia {c['task']}: {c['old']} -> {c['new']}")
    if a.out:
        Path(a.out).write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

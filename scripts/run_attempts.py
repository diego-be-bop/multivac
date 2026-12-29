"""Tentativi multipli con verifica sugli esempi (models/attempts-protocol.md).

Per ogni esercizio:
  1. genera K tentativi indipendenti (tentativo 1 = protocollo: temp 0.2, seed 42; poi temp 0.8,
     seed 43, 44, ...), e per ognuno registra l'esito sugli EXAMPLES (gli esempi scritti nel
     prompt) e l'esito sui test nascosti (check);
  2. simula le strategie:
       S0  primo tentativo (base del protocollo)
       S1  oracolo pass@K: almeno un tentativo passa i test nascosti (tetto, non realizzabile)
       S2  best-of-K: tentativi in sequenza, si tiene il primo che passa gli esempi (altrimenti
           l'ultimo); nessun tentativo nuovo dopo BUDGET secondi
       S3  auto-correzione: se gli esempi falliscono si rimanda al modello il codice con l'errore
           (traceback o chiamata / atteso / ottenuto) finché passano o finisce il BUDGET
       S4  come S3, ma dopo 2 correzioni fallite si riparte da un tentativo nuovo

Regola d'oro: i test nascosti servono SOLO a misurare. Ogni scelta (fermarsi, correggere,
ripartire) dipende solo dagli esempi e dagli errori di esecuzione.

Riuso: S1/S2 si calcolano sugli stessi K tentativi; S3 parte dal tentativo 1 e S4 usa i tentativi
freschi 1, 2, ... già generati (stesso seed e temperatura). Le correzioni sono in cache per
(catena, numero): S3 e S4 condividono le prime 2 correzioni del tentativo 1. Il tempo di ogni
passo è quello misurato quando è stato generato: generazione + esecuzione degli esempi (il
tempo dei test nascosti non conta, perché nell'uso reale non esistono).

Uso (sui visibili; gli held-out richiedono --final, da usare una volta sola, di solito con
--strategy S2 = la sola strategia scelta prima):
    .venv/Scripts/python.exe -u scripts/run_attempts.py \
        --model models/weights/MiniCPM5-2B-Q4_K_M.gguf --split visible

Risultati: evals/results/attempts/<data>_<modello>_<split>.json (salvati dopo ogni esercizio;
--resume riprende un'esecuzione interrotta).
"""
import argparse
import datetime as dt
import json
import statistics
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_eval as E  # noqa: E402

OUT_DIR = E.RESULTS_DIR / "attempts"
FRESH_TEMP = 0.8          # tentativi dal 2 in poi
CORR_TEMP = 0.2           # correzioni: stessa temperatura bassa del protocollo
S4_CORRECTIONS = 2        # S4: correzioni per catena prima di ripartire
MAX_CORRECTIONS = 20      # sicurezza: il limite vero è il budget di tempo

ALL = ["S0", "S1", "S2", "S3", "S4"]

FEEDBACK = ("Your solution does not work on the examples given in the task.\n\n{fb}\n\n"
            "Fix the code. Reply with exactly one ```python code block containing the complete "
            "corrected solution (imports included). Do not include tests or example usage.")
NO_CODE = ("Your reply did not contain a ```python code block. Reply with exactly one ```python "
           "code block containing the complete solution (imports included).")


def fresh_params(i: int):
    """Seed e temperatura del tentativo fresco i (1-based); None = temperatura del protocollo."""
    return (42, None) if i == 1 else (42 + i - 1, FRESH_TEMP)


def set_fresh_temp(t: float):
    global FRESH_TEMP
    FRESH_TEMP = t


def corr_seed(chain: int, j: int) -> int:
    return 1000 + 100 * chain + j


class Runner:
    def __init__(self, a, task_path: Path):
        self.a = a
        self.p = task_path
        self.t = E.load_task(task_path)
        self.system = E.system_prompt(getattr(self.t, "LIBS", []))
        self.cfg = dict(E.CONFIGS["A"])
        self.attempts = []      # tentativi freschi, in ordine
        self.chains = {}        # catena c -> correzioni sul tentativo fresco c

    def step(self, label, seed, temperature, history=None):
        t0 = time.time()
        try:
            resp = E.ask(self.a.port, self.t.PROMPT, self.cfg, self.system, seed=seed,
                         temperature=temperature, history=history)
            msg = resp["choices"][0]["message"]
            content = msg.get("content") or ""
            gen_s = resp["_elapsed_s"]
            tm = resp.get("timings", {})
            finish = resp["choices"][0].get("finish_reason")
            gen_tokens, tok_s = tm.get("predicted_n"), round(tm.get("predicted_per_second", 0), 2)
        except (TimeoutError, OSError) as e:
            content, gen_s, finish, gen_tokens, tok_s = "", time.time() - t0, f"client_error: {e}", None, 0
        code = E.extract_code(content)
        t1 = time.time()
        if code:
            ex_ok, fb, _ = E.run_examples(self.p, code)
        else:
            ex_ok, fb = False, None
        ex_s = time.time() - t1
        hid_ok, hid_err = E.run_solution(self.p, code) if code else (False, "no code")
        s = {"label": label, "seed": seed, "temperature": temperature or E.SAMPLING["protocol"]["temperature"],
             "gen_s": round(gen_s, 1), "ex_s": round(ex_s, 1), "time_s": round(gen_s + ex_s, 1),
             "gen_tokens": gen_tokens, "gen_tok_s": tok_s, "finish_reason": finish,
             "has_code": bool(code), "examples_ok": ex_ok, "feedback": fb, "hidden_ok": hid_ok,
             "hidden_error": hid_err[-300:], "response": content}
        print(f"   {label:8} {s['time_s']:6.1f}s {gen_tokens or 0:5} tok  esempi={'ok' if ex_ok else 'no'}"
              f"  nascosti={'PASS' if hid_ok else 'fail'}", flush=True)
        return s

    def attempt(self, i: int):
        while len(self.attempts) < i:
            n = len(self.attempts) + 1
            seed, temp = fresh_params(n)
            self.attempts.append(self.step(f"a{n}", seed, temp))
        return self.attempts[i - 1]

    def correction(self, c: int, j: int):
        """Correzione j (1-based) della catena che parte dal tentativo fresco c."""
        chain = self.chains.setdefault(c, [])
        while len(chain) < j:
            prev = chain[-1] if chain else self.attempt(c)
            fb = FEEDBACK.format(fb=prev["feedback"]) if prev["has_code"] else NO_CODE
            history = [{"role": "assistant", "content": prev["response"]},
                       {"role": "user", "content": fb}]
            chain.append(self.step(f"a{c}.c{len(chain) + 1}", corr_seed(c, len(chain) + 1),
                                   CORR_TEMP, history))
        return chain[j - 1]

    # ------------------------------------------------------------ strategie
    def run(self, wanted):
        """wanted: strategie da calcolare. S0 è sempre inclusa (è il tentativo 1, gratis).
        Con la sola S2 (verifica held-out) si generano solo i tentativi che S2 usa davvero."""
        K, B = self.a.k, self.a.budget
        if "S1" in wanted:
            for i in range(1, K + 1):
                self.attempt(i)
        res = {}

        a1 = self.attempt(1)
        res["S0"] = self.result(a1, a1["time_s"], ["a1"])
        if "S1" in wanted:
            res["S1"] = self.s1(K)
        if "S2" in wanted:
            res["S2"] = self.s2(K, B)
        if "S3" in wanted:
            res["S3"] = self.s3(B)
        if "S4" in wanted:
            res["S4"] = self.s4(B)
        return res

    def s1(self, K):
        t, path, first = 0.0, [], None
        for s in self.attempts[:K]:
            t += s["time_s"]
            path.append(s["label"])
            if s["hidden_ok"]:
                first = s
                break
        return self.result(first or self.attempts[K - 1], t, path)

    def s2(self, K, B):
        t, path, last = 0.0, [], None
        for i in range(1, K + 1):
            if t >= B:
                break
            s = self.attempt(i)
            t += s["time_s"]
            path.append(s["label"])
            last = s
            if s["examples_ok"]:
                break
        return self.result(last, t, path)

    def s3(self, B):
        a1 = self.attempt(1)
        last, t, path, j = a1, a1["time_s"], ["a1"], 0
        while not last["examples_ok"] and t < B and j < MAX_CORRECTIONS:
            j += 1
            last = self.correction(1, j)
            t += last["time_s"]
            path.append(last["label"])
        return self.result(last, t, path)

    def s4(self, B):
        t, path, c = 0.0, [], 1
        while True:
            last = self.attempt(c)
            t += last["time_s"]
            path.append(last["label"])
            j = 0
            while not last["examples_ok"] and j < S4_CORRECTIONS and t < B:
                j += 1
                last = self.correction(c, j)
                t += last["time_s"]
                path.append(last["label"])
            if last["examples_ok"] or t >= B:
                break
            c += 1
        return self.result(last, t, path)

    @staticmethod
    def result(final, t, path):
        return {"solved": final["hidden_ok"], "claimed": final["examples_ok"],
                "time_s": round(t, 1), "calls": len(path), "final": final["label"], "path": path}


# ---------------------------------------------------------------- riepilogo
def summarize(rows, budget, k):
    out = {}
    for s in [s for s in ALL if all(s in x["strategies"] for x in rows)]:
        r = [x["strategies"][s] for x in rows]
        times = [x["time_s"] for x in r]
        calls = [x["calls"] for x in r]
        out[s] = {
            "solved": sum(x["solved"] for x in r), "n": len(r),
            "solved_leetcode": sum(x["strategies"][s]["solved"] for x in rows if x["category"] != "data"),
            "median_s": round(statistics.median(times), 1), "max_s": max(times),
            "over_budget": sum(t > budget for t in times),
            "calls_total": sum(calls), "calls_median": statistics.median(calls), "calls_max": max(calls),
            # falsi positivi/negativi della scelta finale (S1 usa l'oracolo: non applicabile)
            "false_pos": sum(x["claimed"] and not x["solved"] for x in r),
            "false_neg": sum(not x["claimed"] and x["solved"] for x in r),
            "by_category": {c: f"{sum(x['strategies'][s]['solved'] for x in rows if x['category'] == c)}/"
                               f"{sum(x['category'] == c for x in rows)}"
                            for c in sorted({x["category"] for x in rows})},
        }
    # matrice di confusione esempi / nascosti su tutti i passi generati
    steps = [s for x in rows for s in x["attempts"] + [c for ch in x["chains"].values() for c in ch]]
    fresh = [s for x in rows for s in x["attempts"]]

    def conf(ss):
        return {"steps": len(ss),
                "ex_ok_hidden_ok": sum(s["examples_ok"] and s["hidden_ok"] for s in ss),
                "ex_ok_hidden_fail": sum(s["examples_ok"] and not s["hidden_ok"] for s in ss),
                "ex_fail_hidden_ok": sum(not s["examples_ok"] and s["hidden_ok"] for s in ss),
                "ex_fail_hidden_fail": sum(not s["examples_ok"] and not s["hidden_ok"] for s in ss)}
    out["confusion_all_steps"] = conf(steps)
    out["confusion_fresh_attempts"] = conf(fresh)
    if rows and all("S1" in x["strategies"] for x in rows):  # la curva richiede tutti i K tentativi
        out["pass_at_k_curve"] = [sum(any(s["hidden_ok"] for s in x["attempts"][:i]) for x in rows)
                                  for i in range(1, k + 1)]
    out["median_gen_tok_s"] = round(statistics.median(s["gen_tok_s"] for s in steps if s["gen_tok_s"]), 2)
    return out


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--server", default=str(E.DEFAULT_SERVER))
    ap.add_argument("--split", choices=["visible", "heldout"], default="visible")
    ap.add_argument("--final", action="store_true",
                    help="obbligatorio per gli held-out: la verifica si fa una volta sola")
    ap.add_argument("--only", help="sottostringhe dei nomi degli esercizi, separate da virgola")
    ap.add_argument("--k", type=int, default=8, help="tentativi freschi per S1/S2")
    ap.add_argument("--budget", type=float, default=E.THRESHOLD_S, help="secondi per esercizio (S2-S4)")
    ap.add_argument("--ctx", type=int, default=8192)
    ap.add_argument("--port", type=int, default=8093)
    ap.add_argument("--strategy",
                    help="strategie da calcolare, separate da virgola (es. S2 o S1,S2; S0 è sempre "
                         "inclusa). Per la verifica held-out: solo quella scelta prima, così non si "
                         "vedono le altre e si generano solo i tentativi necessari")
    ap.add_argument("--fresh-temp", type=float, default=FRESH_TEMP,
                    help="temperatura dei tentativi dal 2 in poi (default 0.8)")
    ap.add_argument("--resume", action="store_true", help="riprende dal file di risultati esistente")
    ap.add_argument("--out", help="file dei risultati (default evals/results/attempts/...)")
    a = ap.parse_args()
    if a.split == "heldout" and not a.final:
        ap.error("gli held-out si usano una volta sola, con la strategia scelta: aggiungi --final")

    set_fresh_temp(a.fresh_temp)
    wanted = a.strategy.split(",") if a.strategy else ALL
    if not set(wanted) <= set(ALL[1:]):
        ap.error(f"--strategy: valori ammessi {ALL[1:]}")
    model = Path(a.model).resolve()
    tasks = E.list_tasks(a.split)
    if a.only:
        tasks = [p for p in tasks if any(s in p.stem for s in a.only.split(","))]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    suffix = (f"_t{a.fresh_temp:g}" if a.fresh_temp != 0.8 else "") + (f"_{a.strategy.replace(',', '')}" if a.strategy else "") + ("_partial" if a.only else "")
    out = Path(a.out) if a.out else OUT_DIR / f"{dt.date.today()}_{model.stem}_{a.split}{suffix}.json"
    rows = []
    if a.resume and out.exists():
        rows = json.loads(out.read_text(encoding="utf-8"))["rows"]
    done = {r["task"] for r in rows}

    log_path = Path(tempfile.gettempdir()) / "multivac-llama-server-attempts.log"
    proc, log, load_s = E.start_server(Path(a.server).resolve(), model, a.ctx, a.port, log_path)
    print(f"Modello {model.name} caricato in {load_s:.1f}s; {len(tasks)} esercizi "
          f"({len(done)} già fatti), K={a.k}, budget {a.budget:.0f}s", flush=True)
    meta = {"model": model.name, "split": a.split, "k": a.k, "budget_s": a.budget, "config": "A",
            **E.CONFIGS["A"], "sampling_first": E.SAMPLING["protocol"], "fresh_temperature": FRESH_TEMP,
            "correction_temperature": CORR_TEMP, "strategy": a.strategy or "all", "s4_corrections": S4_CORRECTIONS, "backend": "cpu",
            "load_s": round(load_s, 1)}
    try:
        for p in tasks:
            key = f"{p.parent.name}/{p.stem}"
            if key in done:
                continue
            print(f"== {key}", flush=True)
            r = Runner(a, p)
            t0 = time.time()
            strategies = r.run(wanted)
            rows.append({"task": key, "category": r.t.CATEGORY, "n_examples": len(r.t.EXAMPLES),
                         "strategies": strategies, "attempts": r.attempts,
                         "chains": {str(c): ch for c, ch in r.chains.items()},
                         "wall_s": round(time.time() - t0, 1)})
            print("   " + "  ".join(f"{s}={'PASS' if v['solved'] else 'fail'}({v['time_s']:.0f}s,{v['calls']})"
                                    for s, v in strategies.items()), flush=True)
            meta["peak_ram_gb"] = round(E.peak_ram_gb(proc.pid), 2)
            payload = {"meta": {**meta, "date": dt.datetime.now().isoformat(timespec="seconds")},
                       "summary": summarize(rows, a.budget, a.k), "rows": rows}
            tmp = out.with_suffix(".tmp")
            tmp.write_text(json.dumps(payload, indent=1, ensure_ascii=False), encoding="utf-8")
            tmp.replace(out)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except Exception:
            proc.kill()
        log.close()
    if rows:
        s = summarize(rows, a.budget, a.k)
        print("\n" + json.dumps({k: v for k, v in s.items()}, indent=1))
    print(f"Salvato in {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

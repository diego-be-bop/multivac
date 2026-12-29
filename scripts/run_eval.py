"""Confronto dei modelli di Gold sugli esercizi Python di evals/python/.

Ogni esercizio è un file .py con:
    CATEGORY  categoria (algo, strings, debug, stdlib, data)
    ENTRY     nome della funzione da implementare
    LIBS      (facoltativo) librerie esterne permesse, es. ["numpy", "pandas"]; senza LIBS
              il modello deve usare solo la libreria standard
    PROMPT    testo dato al modello
    REFERENCE soluzione di riferimento (mai mostrata al modello)
    check(f)  asserzioni sulla funzione f; solleva AssertionError se sbagliata
    EXAMPLES  esempi scritti nel PROMPT, come dati: [((args...), atteso), ...] (EXAMPLE_CMP
              facoltativo). Servono a scegliere/correggere i tentativi (run_attempts.py);
              check() invece serve solo a misurare

Il codice del modello viene eseguito in un processo Python separato, in una cartella
temporanea, con timeout (TASK_TIMEOUT_S). Non è una vera sandbox: il codice ha gli stessi
permessi dell'utente. Va bene per codice prodotto da un modello locale su esercizi nostri,
non per codice di provenienza sconosciuta.

Uso:
    # verifica che i test siano corretti (riferimento passa, soluzione vuota fallisce)
    python scripts/run_eval.py --self-check

    # confronto vero (config A = thinking spento, B = thinking con budget)
    python scripts/run_eval.py --model models/weights/Qwen3.5-4B-Q4_K_M.gguf \
        --split visible --config A

Le soluzioni girano con il Python dell'ambiente .venv del progetto (librerie in
evals/requirements.txt), oppure con quello corrente se .venv non esiste.

Risultati: evals/results/<data>_<modello>_<split>_<config>.json
"""
import argparse
import datetime as dt
import importlib.util
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))  # il pacchetto gold/
TASKS_DIR = ROOT / "evals" / "python"
RESULTS_DIR = ROOT / "evals" / "results"
IS_WINDOWS = os.name == "nt"
DEFAULT_SERVER = ROOT / "tools" / "llama-cpu" / ("llama-server.exe" if IS_WINDOWS else "llama-server")
# Python dell'ambiente di valutazione: .venv del progetto (Windows o Linux), altrimenti quello corrente
EVAL_PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")
if not EVAL_PYTHON.exists():
    EVAL_PYTHON = Path(sys.executable)
TASK_TIMEOUT_S = 30      # tempo massimo per i controlli (import di pandas/sklearn ~4 s inclusi)
THRESHOLD_S = 180        # soglia di attesa decisa dall'utente (3 minuti)

SYSTEM = (
    "You are an expert Python programmer. Solve the task. Reply with exactly one "
    "```python code block containing the complete solution (imports included). "
    "{libs} Do not include tests or example usage."
)


def lib_versions(libs):
    """Versioni installate nell'ambiente di valutazione (pandas 3 differisce da pandas 2)."""
    if not libs:
        return {}
    names = {"scikit-learn": "sklearn"}
    code = ("import importlib, json, sys; print(json.dumps({n: importlib.import_module(m).__version__ "
            "for n, m in json.loads(sys.argv[1]).items()}))")
    r = subprocess.run([str(EVAL_PYTHON), "-I", "-c", code,
                        json.dumps({l: names.get(l, l) for l in libs})],
                       capture_output=True, text=True, timeout=60)
    return json.loads(r.stdout)


def system_prompt(libs):
    if not libs:
        return SYSTEM.format(libs="Use only the Python standard library.")
    v = ", ".join(f"{k} {x}" for k, x in lib_versions(libs).items())
    return SYSTEM.format(libs=f"You may use the Python standard library and these installed "
                              f"packages: {v}. No other third-party packages.")

# Configurazioni del protocollo (models/comparison-protocol.md)
CONFIGS = {
    # A: risposta diretta
    "A": {"thinking": False, "max_tokens": 1024},
    # B: ragionamento con budget totale compatibile con la soglia di 3 minuti a ~8 tok/s
    "B": {"thinking": True, "max_tokens": 1400},
}
# --max-tokens cambia il budget (il nome del config diventa es. "B3600"); --reasoning-effort
# fissa il livello di ragionamento per i template che lo supportano (es. Bienenelfe: low/medium/high).

# Campionamento del protocollo; "card" = quello raccomandato da Aleph Alpha per Bienenelfe,
# usato solo per una ripetizione diagnostica che non conta per le soglie.
SAMPLING = {
    "protocol": {"temperature": 0.2, "top_p": 0.95, "min_p": 0.05},
    "card": {"temperature": 1.0, "top_p": 0.99, "top_k": 128, "min_p": 0.0},
}

# Gli EXAMPLES dell'esercizio (gli esempi scritti nel PROMPT) si eseguono con l'harness del motore
# di Gold (gold/verify.py): stesso codice per misure e uso. È la sola verifica che Gold può
# usare per scegliere o correggere i tentativi (models/attempts-protocol.md).
from gold.verify import EXAMPLES_HARNESS, longest_block  # noqa: E402
from gold import verify as _verify, server as _server  # noqa: E402

HARNESS = r'''
import importlib.util, sys, traceback
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
task = load("task", sys.argv[1])
try:
    sol = load("solution", sys.argv[2])
    task.check(getattr(sol, task.ENTRY))
except Exception:
    traceback.print_exc(limit=3)
    sys.exit(1)
print("PASS")
'''


# ---------------------------------------------------------------- esercizi
def load_task(path: Path):
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def list_tasks(split: str):
    splits = ["visible", "heldout"] if split == "all" else [split]
    return [p for s in splits for p in sorted((TASKS_DIR / s).glob("*.py"))]


def run_solution(task_path: Path, code: str):
    """Esegue i controlli dell'esercizio sul codice dato. Ritorna (passato, dettaglio)."""
    with tempfile.TemporaryDirectory(prefix="multivac-eval-") as tmp:
        sol = Path(tmp) / "solution.py"
        sol.write_text(code, encoding="utf-8")
        harness = Path(tmp) / "harness.py"
        harness.write_text(HARNESS, encoding="utf-8")
        try:
            r = subprocess.run([str(EVAL_PYTHON), "-I", str(harness), str(task_path), str(sol)],
                               cwd=tmp, capture_output=True, text=True, timeout=TASK_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            return False, f"timeout ({TASK_TIMEOUT_S}s)"
        ok = r.returncode == 0 and "PASS" in r.stdout
        return ok, "" if ok else (r.stderr or r.stdout)[-600:]


def run_examples(task_path: Path, code: str):
    """Esegue gli EXAMPLES dell'esercizio sul codice. Ritorna (passato, feedback, dettagli).
    Con EXAMPLES vuoto passa se il codice si importa e definisce la funzione."""
    return _verify.run_examples(task_path, code, safe=False)


def extract_code(text: str) -> str:
    return longest_block(text)  # il blocco più lungo è quasi sempre la soluzione


# ---------------------------------------------------------------- server
peak_ram_gb = _server.peak_ram_gb
start_server = _server.start_server


def ask(port: int, prompt: str, cfg: dict, system: str, sampling: str = "protocol",
        seed: int = 42, temperature: float | None = None, history: list | None = None) -> dict:
    """history: messaggi da aggiungere dopo il prompt (es. risposta del modello + feedback, per
    l'auto-correzione di run_attempts.py); temperature sostituisce quella del campionamento."""
    return _server.ask(port, prompt, cfg, system, SAMPLING[sampling], seed=seed,
                       temperature=temperature, history=history)


def looks_like_loop(text: str, finish_reason, n: int = 20, reps: int = 3, tail: int = 300) -> bool:
    """Degenerazione: risposta troncata E un n-gramma di n parole ripetuto >= reps volte nelle
    ultime `tail` parole. (La revisione di Easy parla di token; qui si contano parole separate
    da spazi, un'approssimazione che non richiede il tokenizer.)"""
    if finish_reason != "length":
        return False
    words = text.split()[-tail:]
    seen = {}
    for i in range(len(words) - n + 1):
        g = tuple(words[i:i + n])
        seen[g] = seen.get(g, 0) + 1
        if seen[g] >= reps:
            return True
    return False


# ---------------------------------------------------------------- modalità
def self_check(split: str) -> int:
    bad = no_examples = 0
    for p in list_tasks(split):
        t = load_task(p)
        ok_ref, why = run_solution(p, t.REFERENCE)
        stub = f"def {t.ENTRY}(*args, **kwargs):\n    return None\n"
        ok_stub, _ = run_solution(p, stub)
        # gli esempi del prompt devono essere coerenti con il riferimento
        ok_ex, why_ex, _ = run_examples(p, t.REFERENCE)
        n_ex = len(t.EXAMPLES)
        no_examples += n_ex == 0
        status = "ok" if ok_ref and not ok_stub and ok_ex else "PROBLEMA"
        bad += status != "ok"
        print(f"{status:8} {p.parent.name}/{p.name:40} riferimento={'passa' if ok_ref else 'FALLISCE'}"
              f" stub={'passa (!)' if ok_stub else 'fallisce'}"
              f" esempi={n_ex} {'passano' if ok_ex else 'FALLISCONO'}")
        if not ok_ref:
            print("   ", why.strip().splitlines()[-1] if why.strip() else why)
        if not ok_ex:
            print("   ", why_ex.strip().replace("\n", "\n    "))
    print(f"\nEsercizi senza esempi nel prompt (EXAMPLES = []): {no_examples}")
    print(f"{'Tutto a posto' if not bad else f'{bad} esercizi da sistemare'}")
    return 1 if bad else 0


def evaluate(a) -> int:
    model = Path(a.model).resolve()
    tasks = list_tasks(a.split)
    if a.only:
        tasks = [p for p in tasks if any(s in p.stem for s in a.only.split(","))]
    cfg = dict(CONFIGS[a.config])
    label = a.config
    if a.max_tokens:
        cfg["max_tokens"] = a.max_tokens
        label += str(a.max_tokens)
    if a.reasoning_effort:
        cfg["reasoning_effort"] = a.reasoning_effort
        label += f"-{a.reasoning_effort}"
    if a.sampling != "protocol":
        label += f"-{a.sampling}"
    results_dir = Path(a.results_dir) if a.results_dir else RESULTS_DIR
    results_dir.mkdir(parents=True, exist_ok=True)
    log_path = Path(tempfile.gettempdir()) / "multivac-llama-server.log"
    proc, log, load_s = start_server(Path(a.server).resolve(), model, a.ctx, a.port, log_path, a.ngl)
    print(f"Modello {model.name} caricato in {load_s:.1f}s; {len(tasks)} esercizi, config {label} {cfg}")
    rows = []
    try:
        for p in tasks:
            t = load_task(p)
            libs = getattr(t, "LIBS", [])
            t0 = time.time()
            try:
                resp = ask(a.port, t.PROMPT, cfg, system_prompt(libs), a.sampling)
            except (TimeoutError, OSError) as e:
                # A stuck request must not kill the whole run: record it as a failure.
                el = time.time() - t0
                rows.append({"task": f"{p.parent.name}/{p.stem}", "category": t.CATEGORY, "libs": libs,
                             "passed": False, "elapsed_s": round(el, 1), "over_threshold": True,
                             "finish_reason": "client_timeout", "gen_tokens": None, "gen_tok_s": 0,
                             "prompt_tok_s": 0, "reasoning_chars": 0, "loop": False,
                             "error": f"{type(e).__name__}: {e}", "response": ""})
                print(f"fail  {p.parent.name}/{p.stem:30} {el:6.1f}s  richiesta scaduta")
                continue
            msg = resp["choices"][0]["message"]
            content = msg.get("content") or ""
            code = extract_code(content)
            ok, why = run_solution(p, code) if code else (False, "nessun codice nella risposta")
            tm = resp.get("timings", {})
            row = {
                "task": f"{p.parent.name}/{p.stem}", "category": t.CATEGORY, "libs": libs, "passed": ok,
                "elapsed_s": round(resp["_elapsed_s"], 1),
                "over_threshold": resp["_elapsed_s"] > THRESHOLD_S,
                "finish_reason": resp["choices"][0].get("finish_reason"),
                "gen_tokens": tm.get("predicted_n"),
                "gen_tok_s": round(tm.get("predicted_per_second", 0), 2),
                "prompt_tok_s": round(tm.get("prompt_per_second", 0), 2),
                "reasoning_chars": len(msg.get("reasoning_content") or ""),
                "loop": looks_like_loop((msg.get("reasoning_content") or "") + "\n" + content,
                                        resp["choices"][0].get("finish_reason")),
                "error": why[-400:], "response": content,
            }
            rows.append(row)
            print(f"{'PASS' if ok else 'fail'}  {row['task']:40} {row['elapsed_s']:6.1f}s "
                  f"{row['gen_tokens'] or 0:5} tok  {row['finish_reason']}")
        ram = peak_ram_gb(proc.pid)
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()

    times = [r["elapsed_s"] for r in rows]
    summary = {
        "date": dt.datetime.now().isoformat(timespec="seconds"),
        "model": model.name, "split": a.split, "config": label, **cfg, "sampling": a.sampling,
        "backend": "gpu" if a.ngl else "cpu",
        "n": len(rows), "passed": sum(r["passed"] for r in rows),
        "pass_at_1": round(sum(r["passed"] for r in rows) / max(len(rows), 1), 3),
        "median_s": round(statistics.median(times), 1) if times else None,
        "max_s": max(times) if times else None,
        "over_threshold": sum(r["over_threshold"] for r in rows),
        "loops": sum(r["loop"] for r in rows),
        "truncated": sum(r["finish_reason"] == "length" for r in rows),
        "median_gen_tok_s": round(statistics.median(r["gen_tok_s"] for r in rows), 2) if rows else None,
        "load_s": round(load_s, 1), "peak_ram_gb": round(ram, 2),
        "by_category": {c: f"{sum(r['passed'] for r in rows if r['category'] == c)}/"
                           f"{sum(r['category'] == c for r in rows)}"
                        for c in sorted({r["category"] for r in rows})},
    }
    suffix = "_partial" if a.only else ""  # una prova parziale non sovrascrive i risultati completi
    out = results_dir / f"{dt.date.today()}_{model.stem}_{a.split}_{label}{suffix}.json"
    out.write_text(json.dumps({"summary": summary, "rows": rows}, indent=2, ensure_ascii=False),
                   encoding="utf-8")
    print("\n" + json.dumps(summary, indent=2))
    print(f"Salvato in {out}")
    return 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-check", action="store_true")
    ap.add_argument("--model")
    ap.add_argument("--server", default=str(DEFAULT_SERVER))
    ap.add_argument("--split", choices=["visible", "heldout", "all"],
                    help="default: visible per il confronto, all per --self-check")
    ap.add_argument("--config", choices=list(CONFIGS), default="A")
    ap.add_argument("--only", help="sottostringhe dei nomi degli esercizi, separate da virgola")
    ap.add_argument("--ctx", type=int, default=8192)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--max-tokens", type=int, help="sostituisce il budget del config (es. 3600)")
    ap.add_argument("--reasoning-effort", choices=["low", "medium", "high"],
                    help="livello di ragionamento per i template che lo supportano")
    ap.add_argument("--sampling", choices=list(SAMPLING), default="protocol")
    ap.add_argument("--ngl", type=int, help="layer su GPU passati a llama-server (Kaggle)")
    ap.add_argument("--results-dir", help="cartella dei risultati (default evals/results)")
    a = ap.parse_args()
    if a.self_check:
        return self_check(a.split or "all")
    if not a.model:
        ap.error("--model è obbligatorio (oppure --self-check)")
    a.split = a.split or "visible"
    return evaluate(a)


if __name__ == "__main__":
    sys.exit(main())

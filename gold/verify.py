"""Verifica del codice di Gold: esecuzione in un processo separato e confronto con gli esempi.

L'harness è lo stesso delle misure (spostato da scripts/run_eval.py). Riceve un modulo
"specifica" nello stesso formato degli esercizi di evals/python/:
    ENTRY        nome della funzione da chiamare
    EXAMPLES     [((args...), atteso), ...]; args può essere una funzione senza argomenti che
                 restituisce la tupla; atteso può essere una classe di eccezione
    EXAMPLE_CMP  facoltativo: "approx", "frame", "list" oppure una funzione cmp(ottenuto, atteso)
Campi usati solo dal motore (gli esercizi non li hanno, quindi le misure non cambiano):
    RESOLVE      True: la funzione si cerca anche se ENTRY manca o non c'è nella risposta
                 (per nome, metodi di Solution, nomi degli argomenti, numero di argomenti)
    ARG_NAMES    nomi degli argomenti degli esempi stile LeetCode ("Input: a = 1, b = 2")
    EXAMPLE_ABS  tolleranza assoluta per esempio (float scritti con poche cifre), o None
Con RESOLVE e nessun esempio, la verifica passa se il codice si carica e definisce una funzione.

Non è una sandbox: vedi docs/gold-engine.md, §6.4.
"""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from .config import EXEC_TIMEOUT_S, MEM_LIMIT_MB, PYTHON, NO_WINDOW

EXAMPLES_HARNESS = r'''
import copy, importlib.util, inspect, io, json, math, os, sys, traceback
if os.environ.get("GOLD_MEM_MB"):          # Job Object: memoria, niente processi figli
    # -I non mette la cartella dello script in sys.path: il modulo si carica dal percorso
    _s = importlib.util.spec_from_file_location(
        "gold_jail", os.path.join(os.path.dirname(os.path.abspath(__file__)), "gold_jail.py"))
    _jail = importlib.util.module_from_spec(_s)
    _s.loader.exec_module(_jail)
    if not _jail.apply(int(os.environ["GOLD_MEM_MB"])):
        print("@@EXAMPLES@@" + json.dumps({"examples": [], "entry": None,
              "error": "harness: Job Object not applied"}))
        sys.exit(0)

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod

def norm(x):
    if type(x).__name__ == "Timestamp":
        return str(x)
    if hasattr(x, "tolist") and not isinstance(x, (str, bytes)):  # numpy array / scalar
        return norm(x.tolist())
    if isinstance(x, (list, tuple)):
        return [norm(v) for v in x]
    if isinstance(x, dict):
        return {k: norm(v) for k, v in x.items()}
    return x

def same(a, b, rel, abs_):
    if isinstance(b, bool) or isinstance(a, bool):
        return type(a) is type(b) and a == b
    if isinstance(b, float) or isinstance(a, float):
        if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
            return False
        if math.isnan(a) or math.isnan(b):
            return math.isnan(a) and math.isnan(b)
        return math.isclose(a, b, rel_tol=rel, abs_tol=abs_)
    if isinstance(b, list):
        return isinstance(a, list) and len(a) == len(b) and all(same(x, y, rel, abs_) for x, y in zip(a, b))
    if isinstance(b, dict):
        return isinstance(a, dict) and a.keys() == b.keys() and all(same(a[k], b[k], rel, abs_) for k in b)
    return a == b

def frame_equal(got, exp):
    if type(got).__name__ != "DataFrame":
        return False
    cols = [k for k in exp if k != "__index__"]
    if list(got.columns) != cols:
        return False
    idx = [str(i) for i in got.index] if "__index__" in exp else list(got.index)
    if idx != exp.get("__index__", list(range(len(got)))):
        return False
    return all(same(norm(got[c].tolist()), norm(exp[c]), 1e-9, 1e-12) for c in cols)

def clean_tb(e):
    """Traceback limited to the frames of the solution (the harness frames are noise)."""
    frames = [f for f in traceback.extract_tb(e.__traceback__) if f.filename.endswith("solution.py")]
    for f in frames:
        f.filename = "solution.py"
    if isinstance(e, SyntaxError) and (e.filename or "").endswith("solution.py"):
        e.filename = "solution.py"
    head = "Traceback (most recent call last):\n" + "".join(traceback.format_list(frames[-4:])) if frames else ""
    return (head + "".join(traceback.format_exception_only(type(e), e)))[-1500:]

def short(x, n=300):
    r = repr(x)
    return r if len(r) <= n else r[:n] + "..."

def params(f):
    try:
        return [p for p in inspect.signature(f).parameters.values()
                if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD, p.KEYWORD_ONLY)]
    except (TypeError, ValueError):
        return None

def candidates(sol):
    """Functions defined by the answer (not imported), then the methods of Solution."""
    out = [v for k, v in vars(sol).items()
           if inspect.isfunction(v) and v.__module__ == "solution" and not k.startswith("_")]
    cls = getattr(sol, "Solution", None)
    if inspect.isclass(cls):
        try:
            obj = cls()
            out += [getattr(obj, k) for k, v in vars(cls).items()
                    if inspect.isfunction(v) and not k.startswith("_")]
        except Exception:
            pass
    return out

def resolve(sol, entry, names, n_args):
    """Pick the function to call: by name, then by argument names, then by number of arguments
    (the last defined wins: the answer usually ends with the solution)."""
    cands = candidates(sol)
    if entry:
        named = [f for f in cands if f.__name__ == entry]
        if named:
            return named[-1]
    if names:
        byname = [f for f in cands if params(f) is not None and
                  [p.name for p in params(f)] == list(names)]
        if byname:
            return byname[-1]
    if n_args is not None:
        byn = [f for f in cands if params(f) is not None and
               sum(p.default is p.empty for p in params(f)) <= n_args <= len(params(f))]
        if byn:
            return byn[-1]
    return None

out = {"examples": [], "error": None, "entry": None}
real_stdout = sys.stdout
sys.stdout = io.StringIO()          # the solution may print: keep stdout clean for the JSON
try:
    task = load("task", sys.argv[1])
    examples = list(task.EXAMPLES)
    names = getattr(task, "ARG_NAMES", None)
    tols = getattr(task, "EXAMPLE_ABS", None) or [None] * len(examples)
    entry = getattr(task, "ENTRY", None)
    try:
        sol = load("solution", sys.argv[2])
        if not getattr(task, "RESOLVE", False):
            f = getattr(sol, task.ENTRY)               # benchmark: exactly as in the measures
        elif not examples:
            if not candidates(sol):
                raise NameError("the code defines no function")
            f = None
        else:
            first = examples[0][0]
            first = first() if callable(first) else first
            f = resolve(sol, entry, names, len(first))
            if f is None:
                raise NameError(f"no function matching the examples ({entry or ', '.join(names or [])})")
        out["entry"] = getattr(f, "__name__", None)
    except Exception as e:
        out["error"] = clean_tb(e)
        examples = []
    cmp = getattr(task, "EXAMPLE_CMP", None)
    for (args, exp), tol in zip(examples, tols):
        args = args() if callable(args) else args
        label = out["entry"] or entry
        if names:
            call = f"{label}(" + ", ".join(f"{n}={short(a, 200)}" for n, a in zip(names, args)) + ")"
        else:
            call = f"{label}(" + ", ".join(short(a, 200) for a in args) + ")"
        row = {"call": call, "expected": short(exp), "ok": False}
        try:
            a = copy.deepcopy(args)
            ps = params(f) if names else None
            if names and ps is not None and set(names) <= {p.name for p in ps}:
                got = f(**dict(zip(names, a)))
            else:
                got = f(*a)
            if cmp == "list" or (getattr(task, "RESOLVE", False) and
                                 hasattr(got, "__next__") and not isinstance(exp, type)):
                got = list(got)
            row["got"] = short(got)
            if isinstance(exp, type) and issubclass(exp, BaseException):
                row["expected"] = f"raises {exp.__name__}"
            elif callable(cmp):
                row["ok"] = bool(cmp(got, exp))
            elif cmp == "frame":
                row["ok"] = frame_equal(got, exp)
            elif cmp == "approx":
                row["ok"] = same(norm(got), norm(exp), 1e-3, 1e-3)
            elif tol is not None:
                row["ok"] = same(norm(got), norm(exp), 0.0, tol)
            else:
                row["ok"] = same(norm(got), norm(exp), 1e-9, 1e-12)
        except Exception as e:
            if isinstance(exp, type) and issubclass(exp, BaseException) and isinstance(e, exp):
                row["ok"], row["got"] = True, f"raises {type(e).__name__}"
            else:
                row["got"] = f"raises {type(e).__name__}: {e}"[:300]
                row["traceback"] = clean_tb(e)
                if isinstance(exp, type) and issubclass(exp, BaseException):
                    row["expected"] = f"raises {exp.__name__}"
        out["examples"].append(row)
except Exception:
    out["error"] = "harness: " + traceback.format_exc(limit=3)[-1200:]
sys.stdout = real_stdout
print("@@EXAMPLES@@" + json.dumps(out))
'''

JAIL = Path(__file__).with_name("jail.py")


def run_examples(spec_path: Path, code: str, safe: bool = False):
    """Esegue gli esempi della specifica sul codice. Ritorna (passato, feedback, dettagli).

    safe=False: esattamente come nelle misure (run_eval.py). safe=True (il motore): stdin
    chiuso, ambiente ripulito, PYTHONHASHSEED=0 e Job Object (docs/gold-engine.md, §6.4).
    Il feedback è il testo da rimandare al modello (traceback o atteso/ottenuto)."""
    with tempfile.TemporaryDirectory(prefix="multivac-ex-") as tmp:
        sol = Path(tmp) / "solution.py"
        sol.write_text(code, encoding="utf-8")
        harness = Path(tmp) / "examples_harness.py"
        harness.write_text(EXAMPLES_HARNESS, encoding="utf-8")
        kw = {}
        if safe:
            (Path(tmp) / "gold_jail.py").write_text(JAIL.read_text(encoding="utf-8"), encoding="utf-8")
            keep = ("SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "TEMP", "TMP", "PATH", "PATHEXT",
                    "NUMBER_OF_PROCESSORS", "PROCESSOR_ARCHITECTURE", "USERPROFILE", "HOMEDRIVE",
                    "HOMEPATH", "LOCALAPPDATA", "APPDATA")
            env = {k: v for k, v in os.environ.items() if k.upper() in keep}
            env.update(PYTHONHASHSEED="0", PYTHONIOENCODING="utf-8", GOLD_MEM_MB=str(MEM_LIMIT_MB))
            kw = {"stdin": subprocess.DEVNULL, "env": env, "creationflags": NO_WINDOW}
        cmd = [str(PYTHON), "-I", str(harness), str(spec_path), str(sol)]
        timeout_msg = (False, f"Running the examples took more than {EXEC_TIMEOUT_S} seconds "
                              "(infinite loop or far too slow).", {"error": "timeout"})
        if not safe:
            try:
                r = subprocess.run(cmd, cwd=tmp, capture_output=True, text=True,
                                   timeout=EXEC_TIMEOUT_S, encoding="utf-8", errors="replace")
            except subprocess.TimeoutExpired:
                return timeout_msg
        else:
            r = _run_tree(cmd, tmp, kw)
            if r is None:
                return timeout_msg
    line = next((l for l in reversed(r.stdout.splitlines()) if l.startswith("@@EXAMPLES@@")), None)
    if line is None:
        return False, "The code crashed the Python process:\n" + (r.stderr or r.stdout)[-1200:], \
            {"error": "crash"}
    res = json.loads(line[len("@@EXAMPLES@@"):])
    if res["error"]:
        return False, "Loading the code failed:\n" + res["error"], res
    bad = [e for e in res["examples"] if not e["ok"]]
    if not bad:
        return True, "", res
    parts = []
    for e in bad[:3]:
        p = f"{e['call']}\n  expected: {e['expected']}\n  got:      {e['got']}"
        if e.get("traceback") and not e["expected"].startswith("raises"):
            p += "\n" + e["traceback"].strip()
        parts.append(p)
    return False, f"{len(bad)} of {len(res['examples'])} examples from the task fail:\n\n" + \
        "\n\n".join(parts), res


def _run_tree(cmd, cwd, kw):
    """Come subprocess.run, ma allo scadere del tempo termina l'intero albero di processi:
    .venv\\Scripts\\python.exe è un lanciatore che avvia l'interprete vero come figlio, e
    uccidere solo il lanciatore lascerebbe l'interprete acceso (docs/gold-engine.md, §6.4)."""
    p = subprocess.Popen(cmd, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                         encoding="utf-8", errors="replace", **kw)
    try:
        out, err = p.communicate(timeout=EXEC_TIMEOUT_S)
    except subprocess.TimeoutExpired:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(p.pid)], capture_output=True,
                           creationflags=NO_WINDOW)
        p.kill()
        p.communicate()
        return None
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


# ---------------------------------------------------------------- scelta del codice
BLOCK_RE = re.compile(r"```(?:python|py)?[ \t]*\n(.*?)```", flags=re.S)


def code_blocks(text: str) -> list[str]:
    return BLOCK_RE.findall(text)


def longest_block(text: str) -> str:
    """Come nelle misure (run_eval.extract_code): il blocco più lungo."""
    blocks = code_blocks(text)
    if blocks:
        return max(blocks, key=len)
    return text if "def " in text else ""


def block_defining(text: str, name: str | None) -> str:
    """Il motore con esempi: l'ultimo blocco che definisce la funzione cercata (o, senza nome,
    l'ultimo con un def); il più lungo può essere un esempio d'uso o il codice dell'utente."""
    blocks = code_blocks(text) or ([text] if "def " in text else [])
    pat = re.compile(rf"^\s*def\s+{re.escape(name)}\s*\(", re.M) if name else re.compile(r"^\s*def\s", re.M)
    hits = [b for b in blocks if pat.search(b)]
    if hits:
        return hits[-1]
    hits = [b for b in blocks if re.search(r"^\s*def\s", b, re.M)]
    return hits[-1] if hits else ""


def all_blocks(text: str) -> str:
    """Il motore senza esempi: tutti i blocchi insieme (con il solo ultimo, in una risposta che
    scrive funzione + test si eseguirebbero solo i test)."""
    blocks = code_blocks(text)
    return "\n\n".join(blocks) if blocks else (text if "def " in text else "")

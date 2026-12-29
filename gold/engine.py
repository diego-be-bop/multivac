"""Il motore di Gold (docs/gold-engine.md): una domanda -> una risposta con la sua etichetta.

Flusso: smistamento (route) -> esempi estratti (extract) -> ciclo S2 con verifica (verify) e
filtro anti-incidenti (safety) -> etichetta -> registro JSONL. Il server resta acceso finché
l'Engine è aperto (chat) o per una sola domanda (CLI con argomento).
"""
import datetime as dt
import http.client
import json
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import config as C
from . import extract, route, safety, server, verify

VERSION = "0.3"

# Prompt dei due rami, per versione (la v1 è quella delle misure; vedi models/benchmarks.md).
PROMPTS = {
    "v1": {
        "code": ("You are an expert Python programmer. Solve the task. Reply with exactly one "
                 "```python code block containing the complete solution (imports included). "
                 "{libs} Do not include tests or example usage."),
        "text": "You are Gold, a helpful Python assistant. Put any code in ```python blocks.",
    },
    "v2": {
        "code": ("You are Gold, an expert Python programmer. Start with one to three short sentences: "
                 "if the request is ambiguous, say which interpretation you chose; if the user asks why "
                 "something does not work, explain the cause. Then write exactly one ```python code block "
                 "with the complete solution (imports included), written as functions that return their "
                 "results instead of printing them. {libs} Do not include example usage, and include tests "
                 "only if the user asks for tests. If the user mentions a function, method or library that "
                 "does not exist, say so and use the real alternative."),
        "text": ("You are Gold, a helpful Python assistant. Be accurate and concise. If the question "
                 "contains a false premise, correct it first. If a function, method or library does not "
                 "exist, say so plainly and suggest the real alternative; never invent an API. When you "
                 "work something out (for example a time complexity), reason step by step first and end "
                 "with a single final answer that does not contradict your reasoning. If you are not sure, "
                 "say so. Put any code in ```python blocks."),
    },
}
PROMPT_VERSION = "v1"   # la v2 si adotta solo se supera le soglie (models/benchmarks.md)
LIBS = {"numpy": "numpy", "pandas": "pandas", "scipy": "scipy", "scikit-learn": "sklearn"}


def lib_versions() -> dict:
    """Versioni delle librerie installate nel .venv (pandas 3 differisce da pandas 2)."""
    code = ("import importlib, json, sys\nout = {}\nfor n, m in json.loads(sys.argv[1]).items():\n"
            "    try:\n        out[n] = importlib.import_module(m).__version__\n"
            "    except Exception:\n        pass\nprint(json.dumps(out))")
    r = subprocess.run([str(C.PYTHON), "-I", "-c", code, json.dumps(LIBS)],
                       capture_output=True, text=True, timeout=120, creationflags=C.NO_WINDOW)
    return json.loads(r.stdout or "{}")


def system_code(versions: dict, version: str = PROMPT_VERSION) -> str:
    """Prompt del ramo codice con le librerie davvero installate (§9)."""
    tpl = PROMPTS[version]["code"]
    if not versions:
        return tpl.format(libs="Use only the Python standard library.")
    v = ", ".join(f"{k} {x}" for k, x in versions.items())
    return tpl.format(libs=f"You may use the Python standard library and these installed "
                                   f"packages: {v}. Prefer the standard library when it is enough. "
                                   f"No other third-party packages.")


def kind_of(label: str) -> str:
    """Quanto è stata controllata la risposta, in una parola: l'interfaccia ci sceglie il sigillo.
    Un'etichetta sconosciuta vale "unrun", il caso più debole: mai più verificata di quanto sia."""
    for start, kind in (("✓", "pass"), ("✗ stopped", "stopped"), ("✗", "fail"),
                        ("· loads", "run"), ("· text answer", "text")):
        if label.startswith(start):
            return kind
    return "unrun"      # a rischio, modulo mancante, nessuna funzione, --no-exec, --once


def shorten(text: str, n: int = 900) -> str:
    """Tiene inizio e fine: in un traceback la riga utile è l'ultima."""
    return text if len(text) <= n else f"{text[:n // 3].rstrip()}\n...\n{text[-2 * n // 3:].lstrip()}"


@dataclass
class Result:
    question: str
    branch: str
    route_reason: str
    answer: str = ""
    label: str = ""
    detail: str = ""                       # es. l'esempio che fallisce
    examples: list = field(default_factory=list)
    attempts: list = field(default_factory=list)
    elapsed_s: float = 0.0
    interrupted: bool = False

    @property
    def kind(self) -> str:
        return kind_of(self.label)

    def footer(self) -> str:
        note = "\n  verified on these cases only" if self.label.startswith("✓") else ""
        det = f"\n  {self.detail}" if self.detail else ""
        return f"[{self.label}]{note}{det}"


class Engine:
    def __init__(self, model: Path = C.MODEL, port: int = C.PORT, execute: bool = True,
                 log: bool = True, status=None, prompt: str = PROMPT_VERSION, event=None):
        """status riceve frasi per il terminale; event(tipo, **dati) i passi del ciclo, per l'app."""
        self.model, self.port, self.execute, self.log = Path(model), port, execute, log
        self.prompt = prompt
        self.status = status or (lambda s: print(s, file=sys.stderr, flush=True))
        self.event = event or (lambda kind, **data: None)
        self.proc = self.logf = None
        self._cancel, self._sock = threading.Event(), None
        self.versions = {}

    # ------------------------------------------------------------ server
    def __enter__(self):
        self.status(f"loading {self.model.name}...")
        log_path = Path(tempfile.gettempdir()) / "gold-llama-server.log"
        self.proc, self.logf, load_s = server.start_server(C.SERVER, self.model, C.CTX, self.port, log_path)
        self.versions = lib_versions()
        self.status(f"ready in {load_s:.1f} s")
        return self

    def __exit__(self, *exc):
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        if self.logf:
            self.logf.close()

    # ------------------------------------------------------------ interruzione da un altro thread
    def cancel(self):
        """Ferma la domanda in corso, come Ctrl+C nel terminale. Chiudere il socket fa smettere
        subito llama-server; un'esecuzione di codice già partita finisce da sola (al più 30 s)."""
        self._cancel.set()
        self._hang_up()

    def rearm(self):
        """Dimentica un annullamento precedente. Lo chiama chi usa cancel(), quando annuncia la nuova
        domanda: farlo dentro answer() cancellerebbe uno stop arrivato appena prima."""
        self._cancel.clear()

    def _hang_up(self):
        sock = self._sock
        try:
            sock and sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass

    def _connected(self, sock):
        self._sock = sock
        if self._cancel.is_set():          # annullata mentre ci si collegava
            self._hang_up()

    def _stop_if_cancelled(self):
        if self._cancel.is_set():
            raise KeyboardInterrupt

    # ------------------------------------------------------------ una domanda
    def answer(self, question: str, mode: str = "auto") -> Result:
        """mode: auto (smistamento), once (un tentativo), verify (forza S2)."""
        t0 = time.time()
        ex = extract.extract(question)
        branch, why = route.route(question, len(ex.examples))
        if mode == "once":
            why = f"--once; {why}"
        elif mode == "verify":
            branch, why = "code", "--verify"
        res = Result(question, branch, why, examples=[repr(e[:2]) for e in ex.examples])
        self.event("start", branch=branch, examples=len(ex.examples))
        try:
            if mode == "once" or branch == "text":
                self.single_answer(question, res)
            else:
                self.s2(question, ex, res, t0)
        except KeyboardInterrupt:
            res.interrupted = True
            self.pick_on_interrupt(res)
        res.elapsed_s = round(time.time() - t0, 1)
        if self.log:
            try:
                self.write_log(res)
            except OSError as e:           # disco pieno, file bloccato: la risposta vale più del registro
                self.status(f"log not written: {e}")
        return res

    def generate(self, question, system, seed, temperature, max_tokens):
        self._stop_if_cancelled()
        try:
            resp = server.ask(self.port, question, C.CONFIG_A, system, C.SAMPLING, seed=seed,
                              temperature=temperature, max_tokens=max_tokens, on_connect=self._connected)
        except (OSError, http.client.HTTPException):
            self._stop_if_cancelled()      # il socket l'abbiamo chiuso noi
            raise
        finally:
            self._sock = None
        self._stop_if_cancelled()
        msg = resp["choices"][0]["message"]
        tm = resp.get("timings", {})
        return {"seed": seed, "temperature": temperature or C.SAMPLING["temperature"],
                "response": msg.get("content") or "", "gen_s": round(resp["_elapsed_s"], 1),
                "tokens": tm.get("predicted_n"), "finish": resp["choices"][0].get("finish_reason"),
                "max_tokens": max_tokens}

    def single_answer(self, question, res):
        """Un tentativo senza verifica: ramo testo, oppure --once (con il prompt del suo ramo)."""
        self.status("single attempt, no verification...")
        code = res.branch == "code"
        system = system_code(self.versions, self.prompt) if code else PROMPTS[self.prompt]["text"]
        a = self.generate(question, system, C.FIRST_SEED, None, None)
        res.attempts.append(a)
        res.answer = a["response"]
        res.label = "· code not verified (--once)" if code else "· text answer, not verified"

    def s2(self, question, ex, res, t0):
        """Ciclo S2 (§6): fino a K tentativi, si tiene il primo che passa la verifica."""
        system = system_code(self.versions, self.prompt)
        with tempfile.TemporaryDirectory(prefix="gold-spec-") as tmp:
            spec = Path(tmp) / "spec.py"
            spec.write_text(extract.spec_module(ex), encoding="utf-8")
            n_ex = len(ex.examples)
            if not n_ex:
                self.status("no example in the question: the code will only be loaded, not tested")
            durs, ex_times = [], []
            for i in range(1, C.K + 1):
                elapsed = time.time() - t0
                if durs and elapsed + sum(durs) / len(durs) > C.BUDGET_S:
                    self.status(f"stopping: another attempt would exceed {C.BUDGET_S} s")
                    break
                reserve = (sum(ex_times) / len(ex_times)) if ex_times else 5.0
                max_tok = min(C.CONFIG_A["max_tokens"], int((C.BUDGET_S - elapsed - reserve) * C.TOK_PER_S))
                if max_tok < 128:
                    break
                temp = None if i == 1 else C.FRESH_TEMP
                self.status(f"attempt {i}/{C.K} · {elapsed:.0f} s")
                self.event("attempt", i=i, elapsed=elapsed)
                a = self.generate(question, system, C.FIRST_SEED + i - 1, temp, max_tok)
                a["label"] = f"a{i}"
                res.attempts.append(a)
                durs.append(a["gen_s"])
                self.event("check", i=i, elapsed=time.time() - t0)
                verdict, stop = self.check(a, ex, spec, n_ex)
                ex_times.append(a.get("ex_s", 0))
                durs[-1] += a.get("ex_s", 0)
                if verdict:
                    res.answer, res.label, res.detail = a["response"], verdict, ""
                    return
                if stop:                                   # §6.2: un nuovo tentativo non cura
                    res.answer, res.label, res.detail = a["response"], stop, ""
                    return
                self.status(f"   failed: {a['feedback'].splitlines()[0][:90]}")
                self.event("failed", i=i, elapsed=time.time() - t0)
                self._stop_if_cancelled()
            first = res.attempts[0]
            res.answer = first["response"]
            res.label = "✗ failed verification"
            res.detail = shorten(first.get("feedback", ""))

    def check(self, a, ex, spec, n_ex):
        """Ritorna (etichetta se passa, etichetta se bisogna fermarsi)."""
        text = a["response"]
        code = verify.block_defining(text, ex.entry) if n_ex else verify.all_blocks(text)
        if not re.search(r"^\s*(async\s+)?def\s|^\s*class\s", code, re.M):
            a["feedback"] = "no function"
            return None, "· no function to run"
        if not self.execute:
            a["feedback"] = "--no-exec"
            return None, "· not run (--no-exec)"
        why = safety.risky(code)
        if why:
            a["feedback"] = "risky: " + ", ".join(why)
            return None, f"· not run (risky operations: {', '.join(why)})"
        t = time.time()
        ok, fb, det = verify.run_examples(spec, C.PRELUDE + code, safe=True)
        a["ex_s"] = round(time.time() - t, 1)
        a["examples_ok"], a["feedback"] = ok, fb
        if ok:
            return (f"✓ passes {n_ex} example{'' if n_ex == 1 else 's'} from the question" if n_ex
                    else "· loads without errors, no example to check"), None
        m = re.search(r"No module named '([\w.]+)'", fb)
        if m:
            return None, f"· cannot run here: missing module {m.group(1)}"
        return None, None

    def pick_on_interrupt(self, res):
        passing = [a for a in res.attempts if a.get("examples_ok")]
        if passing and res.examples:        # senza esempi "passes" vorrebbe dire solo "si carica"
            res.answer, res.label = passing[0]["response"], "✓ passes the examples (stopped)"
        elif res.attempts:
            res.answer, res.label = res.attempts[0]["response"], "✗ stopped before passing verification"
            res.detail = shorten(res.attempts[0].get("feedback", ""))
        else:
            res.label = "✗ stopped"

    # ------------------------------------------------------------ registro
    def write_log(self, res):
        C.LOG_DIR.mkdir(parents=True, exist_ok=True)
        now = dt.datetime.now()
        rec = {"date": now.isoformat(timespec="seconds"), "engine": VERSION, "prompt": self.prompt,
               "model": self.model.name,
               **{k: v for k, v in res.__dict__.items()}}
        with open(C.LOG_DIR / f"{now:%Y-%m}.jsonl", "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")

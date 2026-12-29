"""Il ponte tra l'interfaccia (JavaScript) e il motore di Gold (Python).

L'interfaccia chiama i metodi pubblici di Api; il motore lavora in un thread suo, una domanda alla
volta, e manda indietro eventi: loading, start, attempt, check, failed, answer, error. Ogni evento
porta il numero della domanda, così la pagina ignora quelli di una domanda abbandonata.
"""
import json
import queue
import socket
import threading
import time

from gold import extract, route
from gold.engine import Engine

IDLE_S = 600      # dopo 10 minuti senza domande il modello esce dalla RAM (~2.8 GB)


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def to_page(res) -> dict:
    last = next((a for a in res.attempts if a["response"] == res.answer), {})
    return {"q": res.question, "a": res.answer.strip(), "label": res.label, "kind": res.kind,
            "n": len(res.attempts), "s": res.elapsed_s, "examples": len(res.examples),
            "detail": res.detail, "interrupted": res.interrupted, "cut": last.get("finish") == "length"}


class Worker(threading.Thread):
    """Possiede il motore: lo accende, gli passa le domande, lo spegne quando non serve."""

    def __init__(self, emit, make_engine=None, idle_s=IDLE_S):
        super().__init__(daemon=True)
        self.emit, self.idle_s = emit, idle_s
        self.make_engine = make_engine or (lambda event: Engine(port=free_port(), status=lambda s: None, event=event))
        self.jobs, self.engine, self.current = queue.Queue(), None, None
        self.dropped, self.lock = set(), threading.Lock()

    def run(self):
        while True:
            try:
                job = self.jobs.get(timeout=self.idle_s)
            except queue.Empty:
                self.sleep()
                continue
            if job is None:
                return self.sleep()
            rid, question = job
            try:
                self.wake(rid)
                if question is not None:
                    self.answer(rid, question)
            except Exception as e:                  # l'app resta viva e dice che cosa è successo
                self.sleep()                        # un server in cattivo stato si riaccende da capo
                self.emit("error", rid, message=f"{type(e).__name__}: {e}"[:400])

    def wake(self, rid):
        if self.engine and self.engine.proc and self.engine.proc.poll() is None:
            return
        self.sleep()
        self.emit("loading", rid)
        engine = self.make_engine(lambda kind, **d: self.emit(kind, self.current, **d))
        try:
            self.engine = engine.__enter__()
        except BaseException:
            engine.__exit__()
            raise
        self.emit("ready", rid)

    def answer(self, rid, question):
        with self.lock:
            if rid in self.dropped:
                self.dropped.discard(rid)
                return self.emit("dropped", rid)
            self.current = rid
            self.engine.rearm()
        try:
            res = self.engine.answer(question)
        finally:
            with self.lock:
                self.current = None
        self.emit("answer", rid, answer=to_page(res))

    def stop(self, rid):
        with self.lock:
            if self.current == rid:
                self.engine.cancel()
            else:
                self.dropped.add(rid)               # ancora in coda: non parte

    def sleep(self):
        engine, self.engine = self.engine, None
        if engine:
            engine.__exit__()


class Api:
    """I metodi senza trattino basso sono quelli che la pagina può chiamare."""

    def __init__(self, archive, make_engine=None):
        self._archive, self._window = archive, None
        self._worker = Worker(self._emit, make_engine)

    def _start(self, window=None):
        self._window = window
        self._worker.start()

    def _emit(self, kind, rid, **data):
        if self._window:
            msg = json.dumps({"kind": kind, "id": rid, **data}, ensure_ascii=False)
            try:
                self._window.evaluate_js(f"window.fromGold && fromGold({msg})")
            except Exception:
                pass                                # finestra già chiusa

    def _close(self):
        if self._worker.engine:
            self._worker.engine.cancel()
        self._worker.jobs.put(None)
        self._worker.join(timeout=5)            # oltre, ci pensa il Job Object (windows.py)

    def wake(self):
        """Carica il modello in anticipo: all'apertura e quando si ricomincia a scrivere."""
        if not self._worker.engine and self._worker.jobs.empty():
            self._worker.jobs.put((None, None))

    def probe(self, question: str) -> dict:
        """Che cosa farà Gold con questa domanda: stesse regole del motore."""
        ex = extract.extract(question)
        n = len(ex.examples)
        return {"branch": route.route(question, n)[0], "examples": n, "skipped": len(ex.skipped)}

    def ask(self, rid: int, question: str):
        self._worker.jobs.put((rid, question))

    def stop(self, rid: int):
        self._worker.stop(rid)

    def archive_list(self) -> list:
        return self._archive.list()

    def archive_save(self, answer: dict) -> int:
        return self._archive.save(answer)

    def archive_remove(self, saved_id: int):
        self._archive.remove(saved_id)

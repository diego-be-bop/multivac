"""Test dell'app senza finestra e senza modello: etichette, ponte con il motore, archivio.

    .venv/Scripts/python.exe -m unittest tests.test_app -v
"""
import re
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from app.archive import Archive  # noqa: E402
from app.bridge import Api, Worker  # noqa: E402
from gold.engine import Result, kind_of  # noqa: E402

LABELS = {      # tutte le etichette del §7 di docs/gold-engine.md
    "✓ passes 2 examples from the question": "pass", "✓ passes the examples (stopped)": "pass",
    "· loads without errors, no example to check": "run",
    "· not run (risky operations: os.remove)": "unrun",
    "· cannot run here: missing module torch": "unrun", "· no function to run": "unrun",
    "· not run (--no-exec)": "unrun", "· code not verified (--once)": "unrun",
    "✗ failed verification": "fail", "· text answer, not verified": "text",
    "✗ stopped before passing verification": "stopped", "✗ stopped": "stopped",
    "qualcosa di nuovo": "unrun",
}


class Kinds(unittest.TestCase):
    def test_every_label(self):
        for label, kind in LABELS.items():
            self.assertEqual(kind_of(label), kind, label)

    def test_engine_has_no_unlisted_label(self):
        src = (ROOT / "gold" / "engine.py").read_text(encoding="utf-8")
        found = re.findall(r'f?"([✓✗·] [^"{(]{6,})', src)
        self.assertGreater(len(found), 7)
        for start in found:
            self.assertTrue(any(k.startswith(start[:10]) for k in LABELS), start)


class FakeEngine:
    proc = None
    fail = False

    def __init__(self, event):
        self.event, self.cancelled, self.closed = event, threading.Event(), False

    def __enter__(self):
        self.proc = type("P", (), {"poll": lambda s: None})()
        return self

    def __exit__(self, *a): self.closed = True
    def cancel(self): self.cancelled.set()
    def rearm(self): self.cancelled.clear()

    def answer(self, q):
        self.event("start", branch="code", examples=0)
        if q == "rompi":
            raise ConnectionError("server caduto")
        stopped = q == "lunga" and self.cancelled.wait(5)
        return Result(q, "code", "", answer="x", interrupted=stopped,
                      label="✗ stopped" if stopped else "· loads without errors, no example to check")


class Bridge(unittest.TestCase):
    def setUp(self):
        self.events, self.cond, self.engines = [], threading.Condition(), []

        def make(event):
            self.engines.append(FakeEngine(event))
            return self.engines[-1]

        def emit(kind, rid, **data):
            with self.cond:
                self.events.append((kind, rid, data))
                self.cond.notify_all()
        self.w = Worker(emit, make)
        self.w.start()
        self.addCleanup(self.w.jobs.put, None)

    def wait(self, kind, rid):
        with self.cond:
            ok = self.cond.wait_for(lambda: any(e[:2] == (kind, rid) for e in self.events), 5)
        self.assertTrue(ok, f"manca {kind} {rid}: {self.events}")
        return next(e[2] for e in self.events if e[:2] == (kind, rid))

    def test_answer_reaches_the_page(self):
        self.w.jobs.put((1, "q"))
        self.assertEqual(self.wait("answer", 1)["answer"]["kind"], "run")

    def test_stop_running_and_queued(self):
        self.w.jobs.put((1, "lunga"))
        self.wait("start", 1)
        self.w.jobs.put((2, "q"))
        self.w.stop(2)
        self.w.stop(1)
        self.assertTrue(self.wait("answer", 1)["answer"]["interrupted"])
        self.wait("dropped", 2)

    def test_old_stop_does_not_hit_the_next_question(self):
        self.w.jobs.put((1, "lunga"))
        self.wait("start", 1)
        self.w.stop(1)
        self.wait("answer", 1)
        self.w.jobs.put((2, "q"))
        self.assertFalse(self.wait("answer", 2)["answer"]["interrupted"])

    def test_error_restarts_the_engine(self):
        self.w.jobs.put((1, "rompi"))
        self.assertIn("server caduto", self.wait("error", 1)["message"])
        self.w.jobs.put((2, "q"))
        self.wait("answer", 2)
        self.assertEqual(len(self.engines), 2)
        self.assertTrue(self.engines[0].closed)


class Probe(unittest.TestCase):
    def test_same_rules_as_the_engine(self):
        api, q = Api(None), "scrivi una funzione che ordina"
        self.assertEqual(api.probe(q), {"branch": "code", "examples": 0, "skipped": 0})
        self.assertEqual(api.probe(q + "\nInput: [2, 1]\nOutput: [1, 2]")["examples"], 1)
        self.assertEqual(api.probe(q + "\nInput: ciao\nOutput: boh")["examples"], 0)
        self.assertEqual(api.probe("explain decorators")["branch"], "text")


class Saved(unittest.TestCase):
    def test_round_trip(self):
        with tempfile.TemporaryDirectory() as tmp:
            a = Archive(Path(tmp) / "a.db")
            one, two = a.save({"q": "perché?", "kind": "text", "a": "così"}), a.save({"q": "b", "kind": "run", "a": ""})
            self.assertEqual([d["saved"] for d in a.list()], [two, one])
            self.assertEqual(a.list()[1]["q"], "perché?")
            a.remove(two)
            self.assertEqual(len(a.list()), 1)


if __name__ == "__main__":
    unittest.main()

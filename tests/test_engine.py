"""Test del motore senza modello: il server è sostituito da una risposta finta.

    .venv/Scripts/python.exe -m unittest discover -s tests -v
"""
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gold import server  # noqa: E402
from gold.engine import PROMPTS, Engine  # noqa: E402

CODE_Q = "write a function that adds two numbers"
TEXT_Q = "what does a decorator do?"


class Once(unittest.TestCase):
    def run_once(self, question):
        eng = Engine(log=False, status=lambda s: None)
        reply = {"response": "```python\ndef add(a, b):\n    return a + b\n```"}
        with mock.patch.object(eng, "generate", return_value=reply) as gen, \
                mock.patch.object(eng, "check") as check:
            res = eng.answer(question, "once")
        self.assertEqual(gen.call_count, 1)
        check.assert_not_called()
        return res, gen.call_args.args[1]

    def test_code_question_uses_code_prompt(self):
        res, system = self.run_once(CODE_Q)
        self.assertEqual(res.branch, "code")
        self.assertIn("expert Python programmer", system)
        self.assertIn("--once", res.label)

    def test_text_question_uses_text_prompt(self):
        res, system = self.run_once(TEXT_Q)
        self.assertEqual(res.branch, "text")
        self.assertEqual(system, PROMPTS["v1"]["text"])


class Request(unittest.TestCase):
    def test_prompt_cache_is_off(self):
        """Con la cache la stessa domanda con lo stesso seed può cambiare risposta."""
        with mock.patch.object(server.http.client, "HTTPConnection") as conn:
            conn.return_value.getresponse.return_value = mock.Mock(status=200, read=lambda: b"{}")
            server.ask(1, "q", {"thinking": False, "max_tokens": 8}, "s", {})
        sent = json.loads(conn.return_value.request.call_args.args[2])
        self.assertIs(sent["cache_prompt"], False)


class Cancel(unittest.TestCase):
    def test_cancel_before_first_answer(self):
        """Annullata durante la prima generazione: nessuna risposta, etichetta 'stopped'."""
        eng = Engine(log=False, status=lambda s: None)

        def ask(*a, **k):
            eng.cancel()
            raise ConnectionAbortedError
        with mock.patch.object(server, "ask", ask):
            res = eng.answer(CODE_Q)
        self.assertTrue(res.interrupted)
        self.assertEqual((res.label, res.attempts), ("✗ stopped", []))

    def run_with(self, replies, on_check=None, q=CODE_Q + "\nInput: 1, 2\nOutput: 4"):
        """Verifica vera, generazione finta: il motore produce da sé le etichette."""
        eng = Engine(log=False, status=lambda s: None,
                     event=lambda kind, **d: kind == "check" and on_check and on_check(eng))
        reply = [{"choices": [{"message": {"content": r}}], "_elapsed_s": 1} for r in replies]
        with mock.patch.object(server, "ask", side_effect=reply):
            return eng.answer(q)

    def test_stop_during_check_keeps_the_attempt(self):
        res = self.run_with(["```python\ndef add(a, b):\n    return a + b\n```"] * 2, lambda e: e.cancel())
        self.assertEqual((res.kind, len(res.attempts)), ("stopped", 1))
        self.assertIn("expected: 4", res.detail)

    def test_labels_made_by_the_engine(self):
        for code, kind in (("def f(a, b):\n    return 4", "pass"), ("import nonesiste\ndef f(a, b): pass", "unrun"),
                           ("import os\ndef f(a, b):\n    os.remove('x')", "unrun"), ("print(1)", "unrun")):
            self.assertEqual(self.run_with([f"```python\n{code}\n```"]).kind, kind, code)

    def test_log_failure_keeps_the_answer(self):
        eng = Engine(status=lambda s: None)
        with mock.patch.object(eng, "generate", return_value={"response": "ok"}), \
                mock.patch.object(eng, "write_log", side_effect=PermissionError):
            self.assertEqual(eng.answer(TEXT_Q).answer, "ok")

    def test_server_failure_is_not_a_cancel(self):
        eng = Engine(log=False, status=lambda s: None)
        with mock.patch.object(server, "ask", side_effect=ConnectionRefusedError):
            with self.assertRaises(ConnectionRefusedError):
                eng.answer(CODE_Q)


if __name__ == "__main__":
    unittest.main()

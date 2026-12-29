"""Test dell'esecuzione e della verifica (gold/verify.py, gold/jail.py). Nessuno usa il modello.

    .venv/Scripts/python.exe -m unittest discover -s tests -v
"""
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from gold import verify as V  # noqa: E402


def spec(text: str) -> Path:
    d = Path(tempfile.mkdtemp(prefix="gold-test-"))
    p = d / "spec.py"
    p.write_text(text, encoding="utf-8")
    return p


ADD = spec("ENTRY = 'add'\nEXAMPLES = [((1, 2), 3), ((0, 0), 0)]\n")
ANY = spec("ENTRY = None\nRESOLVE = True\nEXAMPLES = []\n")


def python_count() -> int:
    if os.name != "nt":
        return 0
    out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq python.exe", "/NH"],
                         capture_output=True, text=True).stdout
    return sum(1 for line in out.splitlines() if line.lower().startswith("python.exe"))


class TestExamples(unittest.TestCase):
    def test_pass_and_fail(self):
        self.assertTrue(V.run_examples(ADD, "def add(a, b):\n    return a + b\n", safe=True)[0])
        ok, fb, _ = V.run_examples(ADD, "def add(a, b):\n    return a - b\n", safe=True)
        self.assertFalse(ok)
        self.assertIn("expected: 3", fb)

    def test_no_examples_needs_a_function(self):
        self.assertTrue(V.run_examples(ANY, "def f(x):\n    return x\n", safe=True)[0])
        ok, fb, _ = V.run_examples(ANY, "print('hi')\n", safe=True)
        self.assertFalse(ok)
        self.assertIn("defines no function", fb)

    def test_resolve_solution_method_and_arg_names(self):
        s = spec("ENTRY = None\nRESOLVE = True\nARG_NAMES = ['s']\nEXAMPLES = [(('eceba',), 3)]\n")
        code = ("class Solution:\n    def lengthOfLongest(self, s: str) -> int:\n"
                "        return 3 if s == 'eceba' else 0\n")
        self.assertTrue(V.run_examples(s, code, safe=True)[0])

    def test_tolerance_per_example(self):
        s = spec("ENTRY = 'third'\nRESOLVE = True\nEXAMPLES = [((), 0.33)]\nEXAMPLE_ABS = [0.005]\n")
        self.assertTrue(V.run_examples(s, "def third():\n    return 1/3\n", safe=True)[0])


@unittest.skipUnless(os.name == "nt", "Job Object: solo Windows")
class TestJail(unittest.TestCase):
    def test_memory_limit(self):
        code = "def add(a, b):\n    x = bytearray(3 * 1024**3)\n    return a + b\n"
        ok, fb, _ = V.run_examples(ADD, code, safe=True)
        self.assertFalse(ok)
        self.assertIn("MemoryError", fb)

    def test_no_child_processes(self):
        code = ("import subprocess\ndef add(a, b):\n"
                "    subprocess.run(['cmd', '/c', 'echo hi'], check=True)\n    return a + b\n")
        self.assertFalse(V.run_examples(ADD, code, safe=True)[0])

    def test_input_does_not_block(self):
        t0 = time.time()
        ok, fb, _ = V.run_examples(ADD, "x = input()\ndef add(a, b):\n    return a + b\n", safe=True)
        self.assertFalse(ok)
        self.assertIn("EOFError", fb)
        self.assertLess(time.time() - t0, 20)

    def test_timeout_kills_the_interpreter(self):
        before = python_count()
        t0 = time.time()
        ok, fb, det = V.run_examples(ADD, "def add(a, b):\n    while True:\n        pass\n", safe=True)
        self.assertFalse(ok)
        self.assertEqual(det.get("error"), "timeout")
        self.assertLess(time.time() - t0, V.EXEC_TIMEOUT_S + 15)
        time.sleep(1)
        self.assertLessEqual(python_count(), before)


if __name__ == "__main__":
    unittest.main()

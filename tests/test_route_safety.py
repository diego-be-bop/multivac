"""Test dello smistamento (gold/route.py) e del filtro anti-incidenti (gold/safety.py).

    .venv/Scripts/python.exe -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from gold import extract, route, safety  # noqa: E402
from route_prompts import CASES  # noqa: E402


class TestRoute(unittest.TestCase):
    def test_cases(self):
        for q, expected in CASES:
            with self.subTest(q=q[:50]):
                self.assertEqual(route.route(q, len(extract.extract(q).examples))[0], expected)

    def test_pasted_code_does_not_count(self):
        q = "gold what does this do?\n```python\ndef count(xs):\n    return sorted(xs)\n```"
        self.assertEqual(route.route(q)[0], "text")

    def test_why_with_and_without_code(self):
        self.assertEqual(route.route("gold why does sorted() return a list?")[0], "text")
        self.assertEqual(route.route("gold why does this return []?\n```python\ndef f(): return []\n```")[0],
                         "code")


class TestSafety(unittest.TestCase):
    def test_refuses(self):
        for code in ("import shutil\nshutil.rmtree('x')", "import os\nos.remove('a')",
                     "import subprocess", "open('f.txt', 'w').write('x')",
                     "from pathlib import Path\nPath('a').unlink()", "eval('1+1')",
                     "with open('f', mode='a') as fh: pass", "import os\nos.system('dir')"):
            with self.subTest(code=code):
                self.assertTrue(safety.risky(code))

    def test_allows(self):
        for code in ("xs = [1, 2]\nxs.remove(1)", "open('data.csv').read()",
                     "with open('f', encoding='utf-8') as fh: pass", "import os\nos.path.join('a', 'b')",
                     "s = 'a-b'.replace('-', '')", "import numpy as np\nnp.sort([2, 1])"):
            with self.subTest(code=code):
                self.assertEqual(safety.risky(code), [])


if __name__ == "__main__":
    unittest.main()

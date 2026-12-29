"""Test dell'estrattore (gold/extract.py): domande stile LeetCode e casi limite.

    .venv/Scripts/python.exe -m unittest discover -s tests -v
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from gold import extract  # noqa: E402
from leetcode_prompts import CASES  # noqa: E402


def lists(x):
    if isinstance(x, (list, tuple)):
        return [lists(v) for v in x]
    return x


class TestLeetCode(unittest.TestCase):
    def test_cases(self):
        for prompt, names, expected in CASES:
            with self.subTest(prompt=prompt[:40]):
                ex = extract.extract(prompt)
                self.assertEqual(ex.arg_names, names)
                self.assertEqual([(lists(a), lists(e)) for a, e, _ in ex.examples],
                                 [(lists(a), lists(e)) for a, e in expected])


class TestEdgeCases(unittest.TestCase):
    def test_call_style_and_exceptions(self):
        ex = extract.extract('f("1h") -> 3600\nf("") -> raises ValueError\nf("x") -> KeyError')
        self.assertEqual(ex.entry, "f")
        self.assertEqual([(a, e) for a, e, _ in ex.examples],
                         [(("1h",), 3600), (("",), ValueError), (("x",), KeyError)])

    def test_doctest(self):
        ex = extract.extract(">>> add(1, 2)\n3\n>>> add(0, 0)\n0\n")
        self.assertEqual([(a, e) for a, e, _ in ex.examples], [((1, 2), 3), ((0, 0), 0)])

    def test_signature_is_not_an_example(self):
        ex = extract.extract("Implement `f(xs: list[int], k: int) -> int`.")
        self.assertEqual(ex.examples, [])
        self.assertEqual(ex.skipped, [])

    def test_ellipsis_and_prose_are_skipped(self):
        ex = extract.extract('z([1, 2, 3]) -> array([nan, 1.22..., 1.4...])\n"3a" -> "aaa"')
        self.assertEqual(ex.examples, [])

    def test_tolerance_from_written_digits(self):
        ex = extract.extract("Input: x = 3\nOutput: 0.33")
        self.assertAlmostEqual(ex.examples[0][2], 0.005)

    def test_no_examples(self):
        ex = extract.extract("gold sort dict by value")
        self.assertEqual((ex.examples, ex.entry, ex.arg_names), ([], None, None))


if __name__ == "__main__":
    unittest.main()

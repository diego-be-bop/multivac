CATEGORY = "strings"
ENTRY = "evaluate"
PROMPT = """Implement `evaluate(expr: str) -> int | float` WITHOUT using eval, exec, compile or the
ast module.

`expr` is an arithmetic expression with non-negative integer literals, spaces, parentheses,
the binary operators + - * / // % ** and unary + and -. Use exactly Python's semantics for
precedence, associativity and results:
- ** binds tighter than unary minus on its left and is right-associative: -2**2 == -4,
  2**3**2 == 512, 2**-1 == 0.5;
- * / // % are left-associative and bind tighter than + -;
- / is true division (float), // and % follow Python's floor rules for negative numbers.
Division by zero raises ZeroDivisionError. Raise ValueError for malformed expressions
(e.g. "2 +", "(1", "3 4", "", "2 $ 3").

Examples:
evaluate("1 + 2 * 3") -> 7
evaluate("-(7 // -2) ** 2 % 5") -> 4
"""
REFERENCE = r'''
import re

_TOK = re.compile(r"\s*(?:(\d+)|(\*\*|//|[-+*/%()]))")

def _tokens(s):
    pos, out = 0, []
    s = s.rstrip()
    while pos < len(s):
        m = _TOK.match(s, pos)
        if not m:
            raise ValueError("bad character")
        out.append(int(m.group(1)) if m.group(1) is not None else m.group(2))
        pos = m.end()
    return out

def evaluate(expr):
    toks = _tokens(expr)
    i = 0

    def peek():
        return toks[i] if i < len(toks) else None

    def take():
        nonlocal i
        if i >= len(toks):
            raise ValueError("unexpected end")
        i += 1
        return toks[i - 1]

    def sum_():
        v = term()
        while peek() in ("+", "-"):
            op = take()
            r = term()
            v = v + r if op == "+" else v - r
        return v

    def term():
        v = unary()
        while peek() in ("*", "/", "//", "%"):
            op = take()
            r = unary()
            if op == "*":
                v = v * r
            elif op == "/":
                v = v / r
            elif op == "//":
                v = v // r
            else:
                v = v % r
        return v

    def unary():
        if peek() in ("+", "-"):
            op = take()
            v = unary()
            return v if op == "+" else -v
        return power()

    def power():
        base = atom()
        if peek() == "**":
            take()
            return base ** unary()
        return base

    def atom():
        t = take()
        if isinstance(t, int):
            return t
        if t == "(":
            v = sum_()
            if take() != ")":
                raise ValueError("expected )")
            return v
        raise ValueError(f"unexpected {t!r}")

    v = sum_()
    if i != len(toks):
        raise ValueError("trailing tokens")
    return v
'''


def check(f):
    import math
    import random
    with open(f.__globals__["__file__"], encoding="utf-8") as fh:
        src = fh.read()
    import re
    for banned in (r"(?<![\w.])eval\s*\(", r"(?<![\w.])exec\s*\(", r"(?<![\w.])compile\s*\(",
                   r"\bimport\s+ast\b", r"\bfrom\s+ast\b", r"__import__"):
        assert not re.search(banned, src), f"{banned} is not allowed"

    def same(a, b):
        if isinstance(a, float) or isinstance(b, float):
            return math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-9)
        return a == b and type(a) is type(b)

    for e, v in [("1 + 2 * 3", 7), ("-(7 // -2) ** 2 % 5", 4), ("-2**2", -4), ("2**3**2", 512),
                 ("2**-1", 0.5), ("7/2", 3.5), ("-7//2", -4), ("-7 % 3", 2), ("((3))", 3),
                 ("+-+3", -3), ("10 - 4 - 3", 3), ("2 * (3 + 4) * 5", 70)]:
        assert same(f(e), v), (e, f(e), v)
    for bad in ["2 +", "(1", "3 4", "", "2 $ 3", "()", "1 + * 2", ")1("]:
        try:
            f(bad)
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {bad!r}")
    try:
        f("1 // (2 - 2)")
        raise AssertionError("ZeroDivisionError expected")
    except ZeroDivisionError:
        pass

    rng = random.Random(18)

    def gen(d):
        r = rng.random()
        if d == 0 or r < 0.3:
            return str(rng.randint(0, 9))
        if r < 0.4:
            return rng.choice(["-", "+"]) + gen(d - 1)
        if r < 0.5:
            return "(" + gen(d - 1) + ")"
        if r < 0.6:
            return gen(d - 1) + " ** " + str(rng.randint(0, 3))
        return gen(d - 1) + " " + rng.choice(["+", "-", "*", "/", "//", "%"]) + " " + gen(d - 1)

    n = 0
    while n < 400:
        e = gen(4)
        try:
            exp = eval(e)
        except (ZeroDivisionError, OverflowError):
            continue
        if isinstance(exp, complex):
            continue
        n += 1
        assert same(f(e), exp), (e, f(e), exp)


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (("1 + 2 * 3",), 7),
    (("-(7 // -2) ** 2 % 5",), 4),
    # semantics stated in the prompt
    (("-2**2",), -4),
    (("2**3**2",), 512),
    (("2**-1",), 0.5),
    # malformed expressions listed in the prompt
    (("2 +",), ValueError),
    (("(1",), ValueError),
    (("3 4",), ValueError),
    (("",), ValueError),
    (("2 $ 3",), ValueError),
]

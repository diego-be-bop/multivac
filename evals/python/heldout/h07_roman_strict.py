CATEGORY = "strings"
ENTRY = "roman_to_int_strict"
PROMPT = """Implement `roman_to_int_strict(s: str) -> int`.

Convert an uppercase Roman numeral to an integer, accepting ONLY the canonical form of the
numbers 1..3999 (the form produced by the standard conversion: I, IV, V, IX, X, XL, L, XC,
C, CD, D, CM, M). Raise ValueError for anything else, for example "IIII", "IC", "VV",
"MMMM", "IIV", lowercase letters or the empty string.

Examples:
roman_to_int_strict("MCMXCIV") -> 1994
roman_to_int_strict("IC") -> raises ValueError
"""
REFERENCE = r'''
_PAIRS = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
          (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]

def _to_roman(n):
    out = []
    for v, sym in _PAIRS:
        while n >= v:
            out.append(sym)
            n -= v
    return "".join(out)

_TABLE = {_to_roman(n): n for n in range(1, 4000)}

def roman_to_int_strict(s):
    try:
        return _TABLE[s]
    except (KeyError, TypeError):
        raise ValueError(s) from None
'''


def check(f):
    for s, n in [("I", 1), ("III", 3), ("IV", 4), ("IX", 9), ("XIV", 14), ("XL", 40),
                 ("LVIII", 58), ("XCIX", 99), ("CD", 400), ("MCMXCIV", 1994),
                 ("MMXXVI", 2026), ("MMMCMXCIX", 3999)]:
        assert f(s) == n, s
    for bad in ["", "IIII", "IC", "VV", "MMMM", "iv", "IIV", "XM", "VX", "LL", "DD",
                "XXXX", "CCCC", "IXI", "XCX", "MCMC", "ABC", " I"]:
        try:
            f(bad)
        except ValueError:
            continue
        raise AssertionError(f"ValueError expected for {bad!r}")


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [
    (("MCMXCIV",), 1994),
    (("IC",), ValueError),
    # invalid inputs listed in the prompt
    (("IIII",), ValueError),
    (("VV",), ValueError),
    (("MMMM",), ValueError),
    (("IIV",), ValueError),
    (("",), ValueError),
]

CATEGORY = "strings"
ENTRY = "to_words"
PROMPT = """Implement `to_words(n: int) -> str` converting an integer with |n| <= 999 999 999 999 to
English words, using exactly these rules:
- 0 -> "zero"; negative numbers get the prefix "minus ".
- Numbers below 20 use: one two three four five six seven eight nine ten eleven twelve
  thirteen fourteen fifteen sixteen seventeen eighteen nineteen.
- Tens: twenty thirty forty fifty sixty seventy eighty ninety; tens and units are joined by
  a hyphen ("forty-two"), with no hyphen when units are 0 ("forty").
- Hundreds: "<digit> hundred" followed, if the rest is not zero, by a space and the rest
  ("one hundred five", "three hundred twelve"); never the word "and".
- Groups of three digits use the scales billion, million, thousand, written as
  "<group words> <scale>"; groups equal to zero are omitted. All parts are separated by
  single spaces, lowercase, no commas.
Raise ValueError if |n| is too large.

Examples:
to_words(1_000_001) -> "one million one"
to_words(-120_045) -> "minus one hundred twenty thousand forty-five"
"""
REFERENCE = r'''
_SMALL = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
          "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen",
          "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]

def _below_1000(n):
    parts = []
    if n >= 100:
        parts.append(_SMALL[n // 100] + " hundred")
        n %= 100
    if n >= 20:
        parts.append(_TENS[n // 10] + ("-" + _SMALL[n % 10] if n % 10 else ""))
    elif n:
        parts.append(_SMALL[n])
    return " ".join(parts)

def to_words(n):
    if abs(n) > 999_999_999_999:
        raise ValueError(n)
    if n == 0:
        return "zero"
    if n < 0:
        return "minus " + to_words(-n)
    parts = []
    for scale, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (10 ** 3, "thousand"), (1, "")):
        g = n // scale % 1000
        if g:
            parts.append(_below_1000(g) + (" " + name if name else ""))
    return " ".join(parts)
'''


def check(f):
    import random
    fixed = {
        0: "zero", 7: "seven", 13: "thirteen", 20: "twenty", 42: "forty-two", 99: "ninety-nine",
        100: "one hundred", 105: "one hundred five", 312: "three hundred twelve",
        1000: "one thousand", 1_000_001: "one million one", -120_045: "minus one hundred twenty thousand forty-five",
        2_000_000_000: "two billion", 999_999_999_999: "nine hundred ninety-nine billion nine hundred ninety-nine million nine hundred ninety-nine thousand nine hundred ninety-nine",
        10_010: "ten thousand ten", 7_000_300: "seven million three hundred", -1: "minus one",
    }
    for n, w in fixed.items():
        assert f(n) == w, (n, f(n), w)
    for bad in (10 ** 12, -(10 ** 12)):
        try:
            f(bad)
        except ValueError:
            continue
        raise AssertionError("ValueError expected")
    units = "zero one two three four five six seven eight nine".split()
    teens = "ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
    tens = {2: "twenty", 3: "thirty", 4: "forty", 5: "fifty", 6: "sixty", 7: "seventy", 8: "eighty", 9: "ninety"}

    def words3(x):
        h, t, u = x // 100, x // 10 % 10, x % 10
        out = [units[h] + " hundred"] if h else []
        if t == 1:
            out.append(teens[u])
        elif t >= 2:
            out.append(tens[t] + (f"-{units[u]}" if u else ""))
        elif u:
            out.append(units[u])
        return " ".join(out)

    def ref(n):
        if n == 0:
            return "zero"
        if n < 0:
            return "minus " + ref(-n)
        s = f"{n:012d}"
        out = []
        for i, name in enumerate(["billion", "million", "thousand", ""]):
            g = int(s[3 * i:3 * i + 3])
            if g:
                out.append(words3(g) + (" " + name if name else ""))
        return " ".join(out)

    rng = random.Random(119)
    for _ in range(2000):
        n = rng.choice([rng.randint(-999, 999), rng.randint(-10 ** 6, 10 ** 6), rng.randint(-10 ** 12 + 1, 10 ** 12 - 1)])
        assert f(n) == ref(n), (n, f(n), ref(n))


# Examples written in PROMPT, as data (models/attempts-protocol.md). They may be used to
# select or correct attempts; check() is only for measuring.
EXAMPLES = [((1_000_001,), "one million one"),
            ((-120_045,), "minus one hundred twenty thousand forty-five")]

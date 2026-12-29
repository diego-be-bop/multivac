"""Estrattore degli esempi scritti dall'utente nella domanda (docs/gold-engine.md, §5.1).

Legge SOLO il testo dell'utente, mai la risposta del modello. Stili riconosciuti, in ordine:
1. LeetCode:  Input: nums = [1,2], k = 3   Output: 4   (su una o due righe)
2. doctest:   >>> nome(args)  e il risultato sulla riga dopo
3. chiamata:  nome(args) -> risultato   oppure   nome(args) == risultato
4. eccezioni: ... -> raises ValueError  oppure  -> ValueError

Principio: si estrae solo ciò che si legge con certezza. Un esempio sbagliato boccerebbe codice
giusto (falso negativo, oggi zero), quindi nel dubbio l'esempio si scarta e si registra il
motivo. I valori si leggono con ast.literal_eval, mai con eval.
"""
import ast
import builtins
import re
from dataclasses import dataclass, field

IDENT_CALL = re.compile(r"(?<![\w.])([A-Za-z_]\w*)\s*\(")
NOT_ENTRY = {"print", "len", "list", "tuple", "set", "dict", "sorted", "str", "int", "float",
             "range", "array", "type", "isinstance", "max", "min", "sum", "abs"}
EXC_NAMES = {n for n in dir(builtins)
             if isinstance(getattr(builtins, n), type) and issubclass(getattr(builtins, n), BaseException)}


@dataclass
class Extracted:
    entry: str | None = None                 # nome della funzione (None nello stile LeetCode)
    arg_names: list[str] | None = None       # nomi degli argomenti (stile LeetCode)
    examples: list = field(default_factory=list)   # [(args_tuple, atteso, tolleranza)]
    style: str | None = None
    skipped: list[str] = field(default_factory=list)  # esempi visti ma non letti, con il motivo


# ---------------------------------------------------------------- scansione del testo
def scan_balanced(s: str, i: int) -> int:
    """s[i] è una parentesi aperta: indice subito dopo quella che la chiude (stringhe
    comprese), oppure -1."""
    pairs = {"(": ")", "[": "]", "{": "}"}
    stack, q = [], None
    j = i
    while j < len(s):
        c = s[j]
        if q:
            if c == "\\":
                j += 2
                continue
            if c == q:
                q = None
        elif c in "\"'":
            q = c
        elif c in pairs:
            stack.append(pairs[c])
        elif c in ")]}":
            if not stack or stack.pop() != c:
                return -1
            if not stack:
                return j + 1
        j += 1
    return -1


def scan_value(s: str, i: int) -> int:
    """Fine del valore che inizia in s[i]: un letterale tra parentesi o tra virgolette (anche
    preceduto da un segno o da `array`), altrimenti fino a spazio, virgola o punto e virgola."""
    j = i
    if s.startswith("array(", j):
        return scan_balanced(s, j + 5)
    if j < len(s) and s[j] in "-+":
        j += 1
    if j < len(s) and s[j] in "([{":
        return scan_balanced(s, j)
    if j < len(s) and s[j] in "\"'":
        q, k = s[j], j + 1
        while k < len(s):
            if s[k] == "\\":
                k += 2
                continue
            if s[k] == q:
                return k + 1
            k += 1
        return -1
    m = re.compile(r"[^\s,;]+").match(s, j)
    if not m:
        return -1
    end = m.end()
    while end > j and s[end - 1] in ".:)":          # punteggiatura della frase, non del valore
        end -= 1
    return end


def json_words(text: str) -> str:
    """true/false/null (stile LeetCode e JSON) -> True/False/None, fuori dalle stringhe."""
    out, q, i = [], None, 0
    while i < len(text):
        c = text[i]
        if q:
            out.append(c)
            if c == "\\" and i + 1 < len(text):
                out.append(text[i + 1])
                i += 2
                continue
            if c == q:
                q = None
            i += 1
            continue
        if c in "\"'":
            q = c
            out.append(c)
            i += 1
            continue
        m = re.compile(r"\b(true|false|null)\b").match(text, i)
        if m and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] == "_")):
            out.append({"true": "True", "false": "False", "null": "None"}[m.group(1)])
            i = m.end()
            continue
        out.append(c)
        i += 1
    return "".join(out)


def literal(text: str):
    """Valore di un letterale scritto dall'utente. Solleva ValueError se non è un letterale."""
    t = text.strip()
    if t.startswith("array(") and t.endswith(")"):
        t = t[6:-1]                                    # array([2., 1.]) -> [2., 1.]
    if "..." in t or "…" in t:
        raise ValueError("contains ...")
    return ast.literal_eval(json_words(t))


def tolerance(text: str):
    """Tolleranza per i float scritti con poche cifre: metà dell'ultima cifra scritta (0.33 ->
    0.005). None se il risultato non contiene float."""
    decs = [len(m.group(1)) for m in re.finditer(r"(?<![\w.])-?\d+\.(\d*)(?![\w.])", text)]
    if not decs:
        return None
    return 0.5 * 10 ** -min(decs)


def expected(text: str):
    """(atteso, tolleranza) dal testo dopo `->` / `==` / `Output:`. Le eccezioni diventano la
    loro classe."""
    t = text.strip()
    m = re.fullmatch(r"(?:raises\s+)?([A-Z]\w*(?:Error|Exception))", t)
    if m and m.group(1) in EXC_NAMES:
        return getattr(builtins, m.group(1)), None
    return literal(t), tolerance(t)


# ---------------------------------------------------------------- stili
def leetcode(text: str, ex: Extracted):
    for m in re.finditer(r"Input\s*:\s*", text):
        start = m.end()
        out = re.compile(r"\bOutput\s*:\s*").search(text, start)
        if not out:
            continue
        inp = text[start:out.start()].strip()
        end = scan_value(text, out.end())
        if end < 0:
            ex.skipped.append(f"unreadable output after {inp[:40]!r}")
            continue
        out_txt = text[out.end():end]
        try:
            names, args = [], []
            for piece in split_top(inp):
                mm = re.fullmatch(r"\s*([A-Za-z_]\w*)\s*=\s*(.+?)\s*", piece, re.S)
                if mm:
                    names.append(mm.group(1))
                    args.append(literal(mm.group(2)))
                else:
                    args.append(literal(piece))
            if names and len(names) != len(args):
                raise ValueError("argomenti con e senza nome")
            exp, tol = expected(out_txt)
        except (ValueError, SyntaxError) as e:
            ex.skipped.append(f"could not read Input/Output ({e}): {inp[:60]!r}")
            continue
        if names:
            if ex.arg_names and ex.arg_names != names:
                ex.skipped.append(f"different argument names: {names}")
                continue
            ex.arg_names = names
        ex.examples.append((tuple(args), exp, tol))
        ex.style = "leetcode"


def split_top(s: str) -> list[str]:
    """Divide sulle virgole fuori da parentesi e stringhe."""
    parts, depth, q, cur, i = [], 0, None, [], 0
    while i < len(s):
        c = s[i]
        if q:
            cur.append(c)
            if c == "\\" and i + 1 < len(s):
                cur.append(s[i + 1])
                i += 2
                continue
            if c == q:
                q = None
        elif c in "\"'":
            q = c
            cur.append(c)
        elif c in "([{":
            depth += 1
            cur.append(c)
        elif c in ")]}":
            depth -= 1
            cur.append(c)
        elif c == "," and depth == 0:
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    if "".join(cur).strip():
        parts.append("".join(cur))
    return parts


def call_args(name: str, inside: str):
    """Argomenti posizionali letterali di una chiamata; ValueError se non lo sono tutti."""
    tree = ast.parse(f"{name}({inside})", mode="eval")
    call = tree.body
    if not isinstance(call, ast.Call) or call.keywords:
        raise ValueError("argomenti con nome o non letterali")
    return tuple(ast.literal_eval(a) for a in call.args)


def calls(text: str, ex: Extracted):
    """nome(args) -> atteso  /  nome(args) == atteso  /  >>> nome(args) + riga dopo."""
    found = []
    for m in IDENT_CALL.finditer(text):
        name = m.group(1)
        if name in NOT_ENTRY or name in EXC_NAMES:
            continue
        close = scan_balanced(text, m.end() - 1)
        if close < 0:
            continue
        inside = text[m.end():close - 1]
        rest = text[close:]
        op = re.match(r"\s*(->|==)\s*", rest)      # il risultato può andare a capo
        doc = None
        if not op and text[max(0, m.start() - 4):m.start()] == ">>> ":
            doc = re.match(r"[ \t]*\r?\n[ \t]*(?!>>>)(?=\S)", rest)   # risultato sulla riga dopo
        if not op and not doc:
            continue
        vstart = close + (op or doc).end()
        if text.startswith("raises", vstart):
            mm = re.compile(r"raises\s+\w+").match(text, vstart)
            vend = mm.end() if mm else -1
        else:
            vend = scan_value(text, vstart)
        if vend < 0:
            continue
        try:
            args = call_args(name, json_words(inside))
            exp, tol = expected(text[vstart:vend])
        except (ValueError, SyntaxError) as e:
            signature = re.search(r"\w\s*:\s*[A-Za-z_]", inside) and "\"" not in inside
            if not signature and re.search(r"[\[\]{}\"'\d]", inside):  # sembrava un esempio
                ex.skipped.append(f"{name}(...) not read ({e})")
            continue
        found.append((name, args, exp, tol, "doctest" if doc else "call"))
    if not found:
        return
    names = [f[0] for f in found]
    entry = max(set(names), key=names.count)            # la funzione degli esempi
    for name, args, exp, tol, style in found:
        if name != entry:
            ex.skipped.append(f"example for another function: {name}")
            continue
        ex.examples.append((args, exp, tol))
        ex.style = ex.style or style
    ex.entry = entry


def extract(text: str) -> Extracted:
    ex = Extracted()
    leetcode(text, ex)
    if not ex.examples:
        calls(text, ex)
    # duplicati (stesso esempio scritto due volte)
    seen, uniq = set(), []
    for e in ex.examples:
        k = repr(e[:2])
        if k not in seen:
            seen.add(k)
            uniq.append(e)
    ex.examples = uniq
    return ex


def spec_module(ex: Extracted) -> str:
    """Modulo specifica per l'harness di gold/verify.py."""
    def r(v):
        if isinstance(v, type) and issubclass(v, BaseException):
            return v.__name__
        return repr(v)
    lines = [f"ENTRY = {ex.entry!r}", "RESOLVE = True", f"ARG_NAMES = {ex.arg_names!r}",
             "EXAMPLES = ["]
    lines += [f"    ({r(a)}, {r(e)})," for a, e, _ in ex.examples]
    lines += ["]", f"EXAMPLE_ABS = {[t for _, _, t in ex.examples]!r}"]
    return "\n".join(lines) + "\n"

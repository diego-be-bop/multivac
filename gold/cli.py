"""Gold from the command line.

    python gold.py "question"         one question (starts and stops the server, ~3 s)
    python gold.py -                  question from stdin: paste it, then Ctrl+Z and Enter
    python gold.py                    chat: the server stays on; a message ends with a line
                                       containing only "." (or with Ctrl+Z)
The answer goes to stdout, the status to stderr.
"""
# Specifica: docs/gold-engine.md, §8. La docstring qui sopra è anche il testo di --help.
import argparse
import sys
from pathlib import Path

from . import config as C
from .engine import Engine
from . import extract, route

PROMPT_TAG = "you> "


def read_message() -> str | None:
    """Legge un messaggio di più righe: finisce con una riga "." o con EOF. None = uscita."""
    lines = []
    try:
        while True:
            line = input(PROMPT_TAG if not lines else "... ")
            if line.strip() == ".":
                break
            if not lines and line.strip().lower() in ("/exit", "/quit"):
                return None
            lines.append(line)
    except EOFError:
        if not lines:
            return None
    return "\n".join(lines).strip()


def show(res):
    print(res.answer.strip())
    print()
    print(res.footer())
    print(f"  ({res.elapsed_s} s, {len(res.attempts)} attempts, {res.branch} branch: {res.route_reason})",
          file=sys.stderr)


def maybe_ask_example(question: str) -> str:
    """Chat: domanda di codice senza esempi -> si propone di incollarne uno prima di generare."""
    ex = extract.extract(question)
    if ex.examples or route.route(question)[0] != "code":
        return question
    print("No example in the question: the code will only be loaded, not tested. To have it\n"
          "verified, paste an example like `Input: x = [1, 2]  Output: 3` (end with \".\"),\n"
          "or press Enter to go on.", file=sys.stderr)
    extra = read_message()
    return f"{question}\n\n{extra}" if extra else question


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="gold", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("question", nargs="?", help='the question, or "-" to read it from stdin')
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--once", action="store_true", help="one attempt, no verification")
    g.add_argument("--verify", action="store_true", help="force verification (S2)")
    ap.add_argument("--no-exec", action="store_true", help="do not run the code")
    ap.add_argument("--no-log", action="store_true", help="do not log the question")
    ap.add_argument("--model", default=str(C.MODEL))
    a = ap.parse_args(argv)
    mode = "once" if a.once else "verify" if a.verify else "auto"
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")      # ✓ ✗ · nella console di Windows
        except (AttributeError, ValueError):
            pass

    if a.question is not None:
        q = sys.stdin.read() if a.question == "-" else a.question
        if not q.strip():
            print("empty question", file=sys.stderr)
            return 2
        with Engine(Path(a.model), execute=not a.no_exec, log=not a.no_log) as eng:
            res = eng.answer(q.strip(), mode)
        show(res)
        return 0

    with Engine(Path(a.model), execute=not a.no_exec, log=not a.no_log) as eng:
        print('Gold. Multi-line messages: end with a "." line. Leave with /exit or Ctrl+Z.',
              file=sys.stderr)
        while True:
            q = read_message()
            if q is None:
                break
            if not q:
                continue
            q = maybe_ask_example(q)
            show(eng.answer(q, mode))
            print()
    return 0

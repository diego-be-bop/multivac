"""Filtro AST anti-incidenti (docs/gold-engine.md, §6.4).

NON è sicurezza: si aggira con poco (getattr, importlib, stringhe costruite). Serve a evitare
che un errore del modello cancelli file o avvii programmi mentre si verificano gli esempi di un
esercizio di algoritmi, che di queste operazioni non ha bisogno. Un codice rifiutato non viene
eseguito: la risposta si mostra comunque, con l'etichetta "not run (risky operations)".
"""
import ast

BAD_MODULES = {"shutil", "subprocess", "socket", "requests", "urllib", "http", "ctypes",
               "multiprocessing", "ftplib", "smtplib", "telnetlib", "webbrowser", "winreg"}
BAD_CALLS = {"eval", "exec", "compile", "__import__"}
BAD_ATTRS = {"remove", "unlink", "rmdir", "removedirs", "rmtree", "system", "popen", "kill",
             "startfile", "write_text", "write_bytes", "chmod", "rename", "replace_file"}
OS_LIKE = {"os", "shutil", "pathlib", "Path"}


def write_mode(call: ast.Call) -> bool:
    """open(...) con modalità di scrittura ('w', 'a', 'x' o '+')."""
    mode = None
    if len(call.args) >= 2 and isinstance(call.args[1], ast.Constant):
        mode = call.args[1].value
    for kw in call.keywords:
        if kw.arg == "mode" and isinstance(kw.value, ast.Constant):
            mode = kw.value.value
    return isinstance(mode, str) and any(c in mode for c in "wax+")


def risky(code: str) -> list[str]:
    """Motivi per non eseguire il codice (lista vuota = si esegue). Codice non analizzabile:
    nessun motivo, l'errore di sintassi lo mostrerà l'esecuzione."""
    try:
        tree = ast.parse(code)
    except SyntaxError:
        return []
    why = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            why += [f"import {a.name}" for a in node.names if a.name.split(".")[0] in BAD_MODULES]
        elif isinstance(node, ast.ImportFrom) and node.module:
            if node.module.split(".")[0] in BAD_MODULES:
                why.append(f"from {node.module} import ...")
        elif isinstance(node, ast.Call):
            f = node.func
            if isinstance(f, ast.Name) and f.id in BAD_CALLS:
                why.append(f"{f.id}()")
            elif isinstance(f, ast.Name) and f.id == "open" and write_mode(node):
                why.append("open() for writing")
            elif isinstance(f, ast.Attribute) and f.attr in BAD_ATTRS:
                base = f.value
                name = base.id if isinstance(base, ast.Name) else getattr(base, "attr", "")
                # lista.remove(x) è innocuo: si rifiuta solo su os/shutil/pathlib o su un Path
                if f.attr in ("remove", "replace_file") and name not in OS_LIKE:
                    continue
                why.append(f"{name + '.' if name else ''}{f.attr}()")
            elif isinstance(f, ast.Attribute) and f.attr == "open" and write_mode(node):
                why.append(".open() for writing")
    return sorted(set(why))

"""Smistamento della domanda (docs/gold-engine.md, §4): "code" o "text", con regole semplici.

Niente secondo modello: in 8 GB non ce ne stanno due, e un classificatore sarebbe un altro
componente da valutare. Le regole guardano tre cose:
1. esempi riconosciuti dall'estrattore  -> "code" (c'è qualcosa da verificare);
2. intenzioni d'azione forti (scrivi, implementa, correggi, velocizza...) -> "code";
3. intenzioni di spiegazione o conoscenza (spiega, cosa fa, complessità, quale...) -> "text".
Se ci sono sia 2 sia 3 vince l'azione forte (es. "spiegami e correggi"); le azioni deboli
("sort", "return the...") contano solo se non c'è nessuna intenzione di spiegazione.
Senza nessun indizio: "text" (un tentativo, nessuna verifica sprecata).
"""
import re

FLAGS = re.I

STRONG_CODE = [
    r"\b(write|implement|code up|build|create|define)\b",
    r"\b(fix|debug|correct)\b", r"\bcrash(es|ing)?\b", r"\bwrong (answer|result|output)\b",
    r"\b(traceback|exception|\w+Error)\b",
    r"\bsolve\b", r"\bapproach the problem\b", r"\bleetcode\b",
    r"\b(vectori[sz]e|refactor|convert|rewrite|translate)\b",
    r"\b(more efficient|optimi[sz]e|speed (it |this )?up|make (it|this|my code)( \w+)? faster)\b",
    r"\b(give|show) me (a|an|the|some)( \w+)? (function|class|script|code|program)\b",
    r"\b(function|class|script|program) (that|which|to)\b",
    r"\bhelp me (write|define|code|implement)\b",
    # italiano
    r"\b(scrivi|scrivimi|implementa|correggi|sistema|velocizza|ottimizza)\b",
    r"\bfunzione che\b",
]
WEAK_CODE = [
    r"\b(sort|reverse|remove|merge|parse|count|find|filter|flatten|split|group)\b",
    r"\breturns? (the|a|an|all)\b",
    r"\bhow (can|could|do|would) i (return|write|compute|calculate|generate|make|get|turn)\b",
    r"\bslow\b",
]
TEXT = [
    r"\bexplain\b", r"\bspiega(mi)?\b", r"\bwhat does\b", r"\bcosa fa\b",
    r"\b(time|space)? ?complexity\b", r"\bcomplessità\b",
    r"\bdifference between\b", r"\bdifferenza tra\b",
    r"\bwhich (one|function|library|module|package|is|are)\b",
    r"\bwould you (suggest|recommend)\b", r"\bshould i use\b",
    r"\bwhat('s| is| are) (a |an |the )?\w+",
    r"\bhow do i use\b",
]


def hits(patterns, text):
    return [p for p in patterns if re.search(p, text, FLAGS)]


def route(question: str, n_examples: int = 0) -> tuple[str, str]:
    """Ritorna (ramo, motivo). ramo: "code" o "text"."""
    if n_examples:
        return "code", f"{n_examples} examples in the question"
    # il codice incollato non deve contare: "def count(...)" non è una richiesta d'azione
    prose = re.sub(r"```.*?(```|$)", " ", question, flags=re.S)
    has_code = "```" in question
    strong, weak, text = hits(STRONG_CODE, prose), hits(WEAK_CODE, prose), hits(TEXT, prose)
    # "why does ... ?" senza codice incollato è una domanda di conoscenza (s06);
    # con codice incollato è una richiesta di correzione (s02)
    why = re.search(r"\bwhy (does|is|do|am)\b", prose, FLAGS)
    if why and not has_code:
        text.append("why-no-code")
    if strong:
        return "code", f"action: {strong[0]}"
    if why and has_code and not text:
        return "code", "why + pasted code: probably a bug"
    if text:
        return "text", f"explanation/knowledge: {text[0]}"
    if weak:
        return "code", f"weak action: {weak[0]}"
    return "text", "no clue"

"""llama-server: avvio, richieste OpenAI-compatibili, memoria del processo.

Spostato da scripts/run_eval.py: gli script di misura importano da qui, così misure e uso
parlano con il server nello stesso modo.
"""
import ctypes
import http.client
import json
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path

from .config import IS_WINDOWS, NO_WINDOW


def start_server(server: Path, model: Path, ctx: int, port: int, log_path: Path, ngl=None):
    """Avvia llama-server e aspetta che /health risponda. Ritorna (processo, log, secondi)."""
    log = open(log_path, "w", encoding="utf-8", errors="replace")
    cmd = [str(server), "-m", str(model), "-c", str(ctx), "--port", str(port), "--jinja"]
    if ngl is not None:  # layer su GPU (Kaggle); in locale si resta su CPU
        cmd += ["-ngl", str(ngl)]
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, creationflags=NO_WINDOW)
    while True:
        if proc.poll() is not None:
            log.close()
            raise RuntimeError(f"llama-server exited, see {log_path}")
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=2) as r:
                if r.status == 200:
                    return proc, log, time.time() - t0
        except (urllib.error.URLError, ConnectionError, TimeoutError):
            pass
        time.sleep(0.5)


def ask(port: int, prompt: str, cfg: dict, system: str, sampling: dict, seed: int = 42,
        temperature: float | None = None, history: list | None = None,
        max_tokens: int | None = None, on_connect=None) -> dict:
    """Una richiesta di chat. history: messaggi aggiunti dopo il prompt (auto-correzione);
    temperature e max_tokens sostituiscono quelli del campionamento e della configurazione.
    on_connect riceve il socket: chiuderlo da un altro thread interrompe la generazione."""
    kwargs = {"enable_thinking": cfg["thinking"], "thinking": cfg["thinking"]}
    if cfg.get("reasoning_effort"):
        # nel template di Bienenelfe ha la precedenza su enable_thinking
        kwargs["reasoning_effort"] = cfg["reasoning_effort"]
    body = {
        "messages": [{"role": "system", "content": system},
                     {"role": "user", "content": prompt}] + (history or []),
        "max_tokens": max_tokens or cfg["max_tokens"],
        # protocollo: temp 0.2, top_p 0.95, min_p 0.05 (min_p esplicito: è il default di
        # llama-server, usato nel primo confronto). OpenBMB raccomanda min_p 0.0 per MiniCPM5.
        **sampling,
        **({"temperature": temperature} if temperature is not None else {}),
        "seed": seed,
        # cache del prompt spenta: con il prefisso riusato la stessa domanda con lo stesso seed
        # può dare un'altra risposta, a seconda di cosa è stato chiesto prima
        # (models/benchmarks.md, 2026-12-22). Costa il prefill intero a ogni richiesta.
        "cache_prompt": False,
        # nomi diversi a seconda del template: Qwen usa enable_thinking, Granite thinking
        "chat_template_kwargs": kwargs,
    }
    t0 = time.time()
    conn = http.client.HTTPConnection("127.0.0.1", port, timeout=900)
    try:
        conn.connect()
        if on_connect:
            on_connect(conn.sock)
        conn.request("POST", "/v1/chat/completions", json.dumps(body).encode(),
                     {"Content-Type": "application/json"})
        r = conn.getresponse()
        data = r.read()
    finally:
        conn.close()
    if r.status != 200:
        raise RuntimeError(f"llama-server answered {r.status}: {data[:300].decode('utf-8', 'replace')}")
    resp = json.loads(data)
    resp["_elapsed_s"] = time.time() - t0
    return resp


def peak_ram_gb(pid: int) -> float:
    """Picco di memoria residente del server (Windows: PeakWorkingSetSize, Linux: VmHWM)."""
    if not IS_WINDOWS:
        try:
            for line in Path(f"/proc/{pid}/status").read_text().splitlines():
                if line.startswith("VmHWM:"):
                    return int(line.split()[1]) * 1024 / 1e9
        except OSError:
            pass
        return float("nan")
    import ctypes.wintypes as wt

    class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
        _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD)] + [
            (n, ctypes.c_size_t) for n in (
                "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage",
                "QuotaPagedPoolUsage", "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                "PagefileUsage", "PeakPagefileUsage")]

    k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
    h = k32.OpenProcess(0x0410, False, pid)
    if not h:
        return float("nan")
    try:
        c = PROCESS_MEMORY_COUNTERS()
        c.cb = ctypes.sizeof(c)
        psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb)
        return c.PeakWorkingSetSize / 1e9
    finally:
        k32.CloseHandle(h)

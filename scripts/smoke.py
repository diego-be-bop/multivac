"""Prova rapida di un modello GGUF con llama-server.

Avvia llama-server, aspetta che sia pronto, invia un prompt Python, stampa la risposta e
misura: tempo di caricamento, token/s (prefill e generazione), picco di RAM del processo.

Uso:
    python -I scripts/smoke.py --server tools/llama-cpu/llama-server.exe \
        --model models/weights/granite-4.2-3b-Q4_K_M.gguf [--ctx 8192] [--port 8080]

Solo libreria standard: deve funzionare anche offline e senza pacchetti extra.
"""
import argparse
import ctypes
import ctypes.wintypes as wt
import json
import os
import subprocess
import tempfile
import sys
import time
import urllib.error
import urllib.request

PROMPT = (
    "Write a Python function `top_k_words(text: str, k: int) -> list[tuple[str, int]]` that "
    "returns the k most frequent words (case-insensitive, punctuation ignored), sorted by "
    "count descending and then alphabetically. Include a short docstring and two doctest examples."
)


class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
    _fields_ = [
        ("cb", wt.DWORD), ("PageFaultCount", wt.DWORD),
        ("PeakWorkingSetSize", ctypes.c_size_t), ("WorkingSetSize", ctypes.c_size_t),
        ("QuotaPeakPagedPoolUsage", ctypes.c_size_t), ("QuotaPagedPoolUsage", ctypes.c_size_t),
        ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t), ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
        ("PagefileUsage", ctypes.c_size_t), ("PeakPagefileUsage", ctypes.c_size_t),
    ]


def peak_ram_gb(pid: int) -> float:
    """Picco del working set del processo (Windows), in GB."""
    k32, psapi = ctypes.windll.kernel32, ctypes.windll.psapi
    h = k32.OpenProcess(0x0410, False, pid)  # QUERY_INFORMATION | VM_READ
    if not h:
        return float("nan")
    try:
        c = PROCESS_MEMORY_COUNTERS()
        c.cb = ctypes.sizeof(c)
        psapi.GetProcessMemoryInfo(h, ctypes.byref(c), c.cb)
        return c.PeakWorkingSetSize / 1e9
    finally:
        k32.CloseHandle(h)


def get(url: str, timeout: float = 2.0):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return r.status, r.read()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # la console Windows è cp1252
    ap = argparse.ArgumentParser()
    ap.add_argument("--server", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--ctx", type=int, default=8192)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--max-tokens", type=int, default=600)
    ap.add_argument("--extra", default="", help="argomenti extra per llama-server, es. '-ngl 99'")
    a = ap.parse_args()

    cmd = [os.path.abspath(a.server), "-m", os.path.abspath(a.model), "-c", str(a.ctx),
           "--port", str(a.port), "--jinja"]
    cmd += a.extra.split()
    log_path = os.path.join(tempfile.gettempdir(), "multivac-llama-server.log")
    log = open(log_path, "w", encoding="utf-8", errors="replace")
    t0 = time.time()
    # log su file, non su PIPE: llama-server scrive molto e una pipe non letta lo bloccherebbe
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
    base = f"http://127.0.0.1:{a.port}"
    try:
        while True:
            if proc.poll() is not None:
                log.flush()
                print("llama-server terminato. Ultime righe del log:\n",
                      open(log_path, encoding="utf-8", errors="replace").read()[-3000:])
                return 1
            try:
                if get(base + "/health")[0] == 200:
                    break
            except (urllib.error.URLError, ConnectionError, TimeoutError):
                pass
            time.sleep(0.5)
        load_s = time.time() - t0

        body = {
            "messages": [{"role": "user", "content": PROMPT}],
            "max_tokens": a.max_tokens,
            "temperature": 0.2,
            # thinking spento: nomi diversi a seconda del template (Qwen / Granite)
            "chat_template_kwargs": {"enable_thinking": False, "thinking": False},
        }
        req = urllib.request.Request(base + "/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
        t1 = time.time()
        with urllib.request.urlopen(req, timeout=1800) as r:
            resp = json.loads(r.read())
        total_s = time.time() - t1

        msg = resp["choices"][0]["message"]
        tm = resp.get("timings", {})
        print(msg.get("content", ""))
        if msg.get("reasoning_content"):
            print(f"\n[ragionamento: {len(msg['reasoning_content'])} caratteri]")
        print("\n--- misure ---")
        print(f"caricamento modello : {load_s:.1f} s")
        print(f"tempo risposta      : {total_s:.1f} s")
        print(f"prefill             : {tm.get('prompt_n')} token a {tm.get('prompt_per_second', 0):.1f} tok/s")
        print(f"generazione         : {tm.get('predicted_n')} token a {tm.get('predicted_per_second', 0):.1f} tok/s")
        print(f"picco RAM processo  : {peak_ram_gb(proc.pid):.2f} GB")
        print(f"log del server      : {log_path}")
        return 0
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
        log.close()


if __name__ == "__main__":
    sys.exit(main())

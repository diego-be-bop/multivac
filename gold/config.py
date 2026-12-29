"""Parametri del motore di Gold, in un solo posto (docs/gold-engine.md, §11).

Le decisioni dietro i numeri sono nelle note di progetto e in models/benchmarks.md.
"""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IS_WINDOWS = os.name == "nt"
NO_WINDOW = 0x08000000 if IS_WINDOWS else 0   # l'app non ha una console: i processi figli non ne aprano una

# --- modello e server (config A: thinking spento, 1024 token; backend CPU)
SERVER = ROOT / "tools" / "llama-cpu" / ("llama-server.exe" if IS_WINDOWS else "llama-server")
MODEL = ROOT / "models" / "weights" / "MiniCPM5-2B-Q4_K_M.gguf"
CTX = 8192
PORT = 8095                       # 8093 run_attempts, 8094 run_real: niente collisioni
CONFIG_A = {"thinking": False, "max_tokens": 1024}
SAMPLING = {"temperature": 0.2, "top_p": 0.95, "min_p": 0.05}

# --- modo d'uso S2 (decisione del 2026-12-21)
K = 8                             # tentativi al massimo
BUDGET_S = 180                    # soglia di attesa: 3 minuti, contati sulla fine (§6.3)
FIRST_SEED = 42                   # tentativo i: seed 42 + i - 1
FRESH_TEMP = 0.8                  # temperatura dei tentativi dopo il primo
TOK_PER_S = 19.0                  # velocità misurata di MiniCPM5 su questo PC (per §6.3)

# --- esecuzione del codice (§6.4)
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if IS_WINDOWS else "bin/python")
if not PYTHON.exists():
    PYTHON = Path(sys.executable)
EXEC_TIMEOUT_S = 30               # import di pandas/sklearn ~4 s inclusi
MEM_LIMIT_MB = 1024               # Job Object; riserva 2048 se pandas + sklearn non ci stanno
PRELUDE = "from typing import *\n"  # il codice degli utenti usa List, Optional... senza import

# --- registro (§10)
LOG_DIR = ROOT / "data" / "gold-log"

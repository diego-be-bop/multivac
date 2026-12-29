"""Archivio delle risposte salvate: un file SQLite locale, fuori da git (domande personali)."""
import datetime as dt
import json
import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA = """CREATE TABLE IF NOT EXISTS saved (
    id INTEGER PRIMARY KEY AUTOINCREMENT, date TEXT NOT NULL, casa TEXT NOT NULL,
    question TEXT NOT NULL, kind TEXT NOT NULL, answer TEXT NOT NULL)"""


class Archive:
    """Una connessione per operazione: le chiamate dell'interfaccia arrivano da thread diversi."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._run(SCHEMA)

    def _run(self, sql, args=()):
        with closing(sqlite3.connect(self.path)) as db, db:
            cur = db.execute(sql, args)
            return cur.fetchall(), cur.lastrowid

    def save(self, answer: dict, casa: str = "gold") -> int:
        now = dt.datetime.now().isoformat(timespec="seconds")
        return self._run("INSERT INTO saved (date, casa, question, kind, answer) VALUES (?, ?, ?, ?, ?)",
                         (now, casa, answer["q"], answer["kind"], json.dumps(answer, ensure_ascii=False)))[1]

    def list(self) -> list[dict]:
        rows, _ = self._run("SELECT id, date, answer FROM saved ORDER BY id DESC")
        return [{**json.loads(a), "saved": i, "date": d} for i, d, a in rows]

    def remove(self, saved_id: int):
        self._run("DELETE FROM saved WHERE id = ?", (int(saved_id),))

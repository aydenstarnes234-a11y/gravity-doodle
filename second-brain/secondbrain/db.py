"""SQLite storage. One local file; nothing leaves the machine from here."""
from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import date, datetime, timedelta

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL,
    reply TEXT,
    follow_up TEXT,
    result_json TEXT           -- what was added/removed/rejected, for the audit trail
);
CREATE TABLE IF NOT EXISTS facts (
    id INTEGER PRIMARY KEY,
    category TEXT NOT NULL,
    data_json TEXT NOT NULL,
    origin TEXT NOT NULL,      -- 'ai' (inferred from a message), 'user' (edited by you), 'seed'
    source_message_id INTEGER REFERENCES messages(id) ON DELETE SET NULL,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS facts_category ON facts(category);
CREATE TABLE IF NOT EXISTS chat (
    id INTEGER PRIMARY KEY,
    role TEXT NOT NULL,        -- 'user' or 'assistant'
    text TEXT NOT NULL,
    changes_json TEXT,         -- what the assistant changed in this turn
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS briefs (
    day TEXT PRIMARY KEY,
    profile_hash TEXT NOT NULL,
    ai_json TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


def default_path() -> str:
    return os.environ.get("SECOND_BRAIN_DB") or os.path.join(os.path.expanduser("~"), ".second-brain", "brain.db")


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class DB:
    def __init__(self, path: str | None = None):
        self.path = path or default_path()
        if self.path != ":memory:":
            os.makedirs(os.path.dirname(os.path.abspath(self.path)), exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA foreign_keys = ON")
        self.conn.executescript(SCHEMA)

    # ---- messages ---------------------------------------------------------
    def add_message(self, text: str) -> int:
        cur = self.conn.execute("INSERT INTO messages(text, created_at) VALUES (?, ?)", (text, _now()))
        self.conn.commit()
        return cur.lastrowid

    def finish_message(self, mid: int, reply: str, follow_up: str | None, result: dict):
        self.conn.execute("UPDATE messages SET reply=?, follow_up=?, result_json=? WHERE id=?",
                          (reply, follow_up, json.dumps(result), mid))
        self.conn.commit()

    def messages(self, limit: int = 200) -> list[dict]:
        rows = self.conn.execute("SELECT * FROM messages ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        out = []
        for r in rows:
            d = dict(r)
            d["result"] = json.loads(d.pop("result_json") or "{}")
            out.append(d)
        return out

    def last_message(self) -> dict | None:
        m = self.messages(1)
        return m[0] if m else None

    def delete_message(self, mid: int, with_facts: bool = False):
        if with_facts:
            self.conn.execute("DELETE FROM facts WHERE source_message_id=?", (mid,))
        self.conn.execute("DELETE FROM messages WHERE id=?", (mid,))
        self.conn.commit()

    # ---- facts ------------------------------------------------------------
    def add_fact(self, category: str, data: dict, origin: str = "ai", source_message_id: int | None = None) -> int:
        now = _now()
        cur = self.conn.execute(
            "INSERT INTO facts(category, data_json, origin, source_message_id, created_at, updated_at) VALUES (?,?,?,?,?,?)",
            (category, json.dumps(data, sort_keys=True), origin, source_message_id, now, now))
        self.conn.commit()
        return cur.lastrowid

    def update_fact(self, fid: int, data: dict, origin: str = "user"):
        self.conn.execute("UPDATE facts SET data_json=?, origin=?, updated_at=? WHERE id=?",
                          (json.dumps(data, sort_keys=True), origin, _now(), fid))
        self.conn.commit()

    def delete_fact(self, fid: int):
        self.conn.execute("DELETE FROM facts WHERE id=?", (fid,))
        self.conn.commit()

    def get_fact(self, fid: int) -> dict | None:
        r = self.conn.execute("SELECT * FROM facts WHERE id=?", (fid,)).fetchone()
        return self._fact(r) if r else None

    def facts(self, category: str | None = None) -> list[dict]:
        if category:
            rows = self.conn.execute("SELECT * FROM facts WHERE category=? ORDER BY id", (category,)).fetchall()
        else:
            rows = self.conn.execute("SELECT * FROM facts ORDER BY category, id").fetchall()
        return [self._fact(r) for r in rows]

    def logs_since(self, since: date) -> list[dict]:
        return [f for f in self.facts("log") if f["data"].get("date", "") >= since.isoformat()]

    @staticmethod
    def _fact(r) -> dict:
        d = dict(r)
        d["data"] = json.loads(d.pop("data_json"))
        return d

    def profile_hash(self, log_window_start: date | None = None) -> str:
        """Changes whenever a fact that affects the brief changes."""
        start = (log_window_start or date.today() - timedelta(days=7)).isoformat()
        h = hashlib.sha256()
        for f in self.facts():
            if f["category"] == "log" and f["data"].get("date", "") < start:
                continue
            h.update(f"{f['id']}|{f['category']}|{json.dumps(f['data'], sort_keys=True)}\n".encode())
        return h.hexdigest()[:16]

    # ---- briefs (cache of the AI part only) -------------------------------
    def get_brief(self, day: date) -> dict | None:
        r = self.conn.execute("SELECT * FROM briefs WHERE day=?", (day.isoformat(),)).fetchone()
        if not r:
            return None
        return {"profile_hash": r["profile_hash"], "ai": json.loads(r["ai_json"]), "created_at": r["created_at"]}

    def save_brief(self, day: date, profile_hash: str, ai: dict):
        self.conn.execute("INSERT OR REPLACE INTO briefs(day, profile_hash, ai_json, created_at) VALUES (?,?,?,?)",
                          (day.isoformat(), profile_hash, json.dumps(ai), _now()))
        self.conn.commit()

    def clear_briefs(self):
        self.conn.execute("DELETE FROM briefs")
        self.conn.commit()

    # ---- assistant chat -----------------------------------------------------
    def add_chat(self, role: str, text: str, changes: list | None = None) -> int:
        cur = self.conn.execute("INSERT INTO chat(role, text, changes_json, created_at) VALUES (?,?,?,?)",
                                (role, text, json.dumps(changes or []), _now()))
        self.conn.commit()
        return cur.lastrowid

    def chat_history(self, limit: int = 100) -> list[dict]:
        """Oldest first; never starts with an assistant turn."""
        rows = self.conn.execute("SELECT * FROM chat ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        out = [{**dict(r), "changes": json.loads(r["changes_json"] or "[]")} for r in reversed(rows)]
        for o in out:
            o.pop("changes_json", None)
        while out and out[0]["role"] != "user":
            out.pop(0)
        return out

    def clear_chat(self):
        self.conn.execute("DELETE FROM chat")
        self.conn.commit()

    # ---- settings (password hash, session key) ----------------------------
    def get_setting(self, key: str) -> str | None:
        r = self.conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return r["value"] if r else None

    def set_setting(self, key: str, value: str):
        self.conn.execute("INSERT OR REPLACE INTO settings(key, value) VALUES (?, ?)", (key, value))
        self.conn.commit()

    def delete_setting(self, key: str):
        self.conn.execute("DELETE FROM settings WHERE key=?", (key,))
        self.conn.commit()

    # ---- whole-db ---------------------------------------------------------
    def is_empty(self) -> bool:
        return self.conn.execute("SELECT COUNT(*) FROM facts").fetchone()[0] == 0 and \
            self.conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0] == 0

    def wipe(self):
        self.conn.executescript("DELETE FROM facts; DELETE FROM messages; DELETE FROM briefs; DELETE FROM chat;")
        self.conn.commit()

    def export(self) -> dict:
        return {"exported_at": _now(), "facts": self.facts(), "messages": self.messages(10_000),
                "assistant_chat": self.chat_history(100_000)}

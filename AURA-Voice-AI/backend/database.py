"""SQLite storage: messages, memories, tasks, reminders and usage metrics."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Dict, List, Optional

import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS memories (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    content TEXT NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    text TEXT NOT NULL,
    remind_at TEXT NOT NULL,
    done INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS usage (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT,
    stt_ms REAL,
    llm_ms REAL,
    tools_used INTEGER,
    created_at TEXT NOT NULL
);
"""


@contextmanager
def get_conn():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(SCHEMA)


# ---------------------------------------------------------------- messages
def add_message(session_id: str, role: str, content: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
            (session_id, role, content, now()),
        )


def get_history(session_id: str, limit: int = 10) -> List[Dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
    return [dict(r) for r in reversed(rows)]


def list_messages(limit: int = 40) -> List[Dict]:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, session_id, role, content, created_at FROM messages ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in reversed(rows)]


# ---------------------------------------------------------------- memories
def add_memory(content: str) -> int:
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT id FROM memories WHERE lower(content) = lower(?)", (content,)
        ).fetchone()
        if existing:
            return existing["id"]
        cur = conn.execute(
            "INSERT INTO memories (content, created_at) VALUES (?, ?)", (content, now())
        )
        return cur.lastrowid


def list_memories() -> List[Dict]:
    with get_conn() as conn:
        rows = conn.execute("SELECT id, content, created_at FROM memories ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


def delete_memory(memory_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
        return cur.rowcount > 0


# ------------------------------------------------------------------- tasks
def add_task(title: str) -> int:
    with get_conn() as conn:
        cur = conn.execute("INSERT INTO tasks (title, created_at) VALUES (?, ?)", (title, now()))
        return cur.lastrowid


def list_tasks(include_done: bool = True) -> List[Dict]:
    query = "SELECT id, title, done, created_at FROM tasks"
    if not include_done:
        query += " WHERE done = 0"
    query += " ORDER BY done ASC, id DESC"
    with get_conn() as conn:
        rows = conn.execute(query).fetchall()
    return [dict(r) for r in rows]


def set_task_done(task_id: int, done: bool) -> bool:
    with get_conn() as conn:
        cur = conn.execute("UPDATE tasks SET done = ? WHERE id = ?", (1 if done else 0, task_id))
        return cur.rowcount > 0


def complete_task_by_title(title: str) -> Optional[str]:
    """Mark the first open task whose title contains the given text as done."""
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id, title FROM tasks WHERE done = 0 AND lower(title) LIKE ? ORDER BY id DESC LIMIT 1",
            ("%" + title.lower() + "%",),
        ).fetchone()
        if not row:
            return None
        conn.execute("UPDATE tasks SET done = 1 WHERE id = ?", (row["id"],))
        return row["title"]


def delete_task(task_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        return cur.rowcount > 0


# --------------------------------------------------------------- reminders
def add_reminder(text: str, remind_at: str) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO reminders (text, remind_at, created_at) VALUES (?, ?, ?)",
            (text, remind_at, now()),
        )
        return cur.lastrowid


def list_reminders(include_done: bool = False) -> List[Dict]:
    query = "SELECT id, text, remind_at, done FROM reminders"
    if not include_done:
        query += " WHERE done = 0"
    query += " ORDER BY remind_at ASC"
    with get_conn() as conn:
        rows = conn.execute(query).fetchall()
    return [dict(r) for r in rows]


def pop_due_reminders() -> List[Dict]:
    """Return reminders whose time has come and mark them as delivered."""
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT id, text, remind_at FROM reminders WHERE done = 0 AND remind_at <= ? ORDER BY remind_at",
            (now(),),
        ).fetchall()
        for row in rows:
            conn.execute("UPDATE reminders SET done = 1 WHERE id = ?", (row["id"],))
    return [dict(r) for r in rows]


def delete_reminder(reminder_id: int) -> bool:
    with get_conn() as conn:
        cur = conn.execute("DELETE FROM reminders WHERE id = ?", (reminder_id,))
        return cur.rowcount > 0


# ------------------------------------------------------------------- usage
def add_usage(session_id: str, stt_ms: float, llm_ms: float, tools_used: int) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO usage (session_id, stt_ms, llm_ms, tools_used, created_at) VALUES (?, ?, ?, ?, ?)",
            (session_id, stt_ms, llm_ms, tools_used, now()),
        )


def usage_stats() -> Dict:
    with get_conn() as conn:
        row = conn.execute(
            """SELECT COUNT(*) AS requests,
                      AVG(CASE WHEN stt_ms > 0 THEN stt_ms END) AS avg_stt,
                      AVG(llm_ms) AS avg_llm,
                      SUM(tools_used) AS tool_calls
               FROM usage"""
        ).fetchone()
    return {
        "requests": row["requests"] or 0,
        "avg_stt_ms": int(row["avg_stt"] or 0),
        "avg_llm_ms": int(row["avg_llm"] or 0),
        "tool_calls": int(row["tool_calls"] or 0),
    }

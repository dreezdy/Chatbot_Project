"""Database for storage of conversations"""
import sqlite3
from pathlib import Path
from uuid import uuid4
from datetime import datetime, timezone

def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def _connect(path):
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db(path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with _connect(path) as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS chats (
                id TEXT PRIMARY KEY,
                owner TEXT NOT NULL,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id TEXT NOT NULL REFERENCES chats(id) ON DELETE CASCADE,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_chats_owner ON chats(owner);
            CREATE INDEX IF NOT EXISTS idx_messages_chat ON messages(chat_id, id);
            """
        )


def list_chats(path, owner):
    with _connect(path) as conn:
        return [dict(r) for r in conn.execute(
            "SELECT id, title, created_at FROM chats WHERE owner = ? ORDER BY created_at DESC, rowid DESC", (owner,))]


def new_chat(path, owner, title):
    chat_id = str(uuid4())
    with _connect(path) as conn:
        conn.execute(
            "INSERT INTO chats (id, owner, title, created_at) VALUES (?, ?, ?, ?)",
            (chat_id, owner, title.strip()[:100] or "New Conversation", _now())
        )
    return chat_id


def chats_exists(path, owner, chat_id):
    with _connect(path) as conn:
        return conn.execute(
            "SELECT 1 FROM chats WHERE id = ? AND owner = ?", (chat_id, owner)
        ).fetchone() is not None


def rename_chat(path, owner, chat_id, new_title):
    if not title.strip():
        return
    with _connect(path) as conn:
        conn.execute(
            "UPDATE chats SET title = ? WHERE id = ? AND owner = ?",
            (title.strip()[:100], chat_id, owner)
        )


def delete_chat(path, owner, chat_id):
    with _connect(path) as conn:
        conn.execute(
            "DELETE FROM chats WHERE id = ? AND owner = ?", (chat_id, owner)
        )


def add_message(path, owner, chat_id, role, content):
    if role not in ("user", "assistant"):
        raise ValueError("Invalid message role")
    with _connect(path) as conn:
        cursor = conn.execute(
            """INSERT INTO messages (chat_id, role, content, created_at)
            SELECT id,?,?,? FROM chats WHERE id = ? AND owner = ?""",
            (role, content, _now(), chat_id, owner))
        if cursor.rowcount != 1:
            raise ValueError("Chat not found")


def messages(path, owner, chat_id):
    with _connect(path) as conn:
        return [dict(r) for r in conn.execute(
            """
            SELECT m.role, m.content, m.created_at FROM messages m 
            JOIN chats c ON c.id = m.chat_id
            WHERE c.id = ? AND c.owner = ? ORDER BY m.id
            """,
            (chat_id, owner)
        )]

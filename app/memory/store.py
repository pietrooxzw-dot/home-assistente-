"""SQLite storage for chat history and house-wide long-term memories."""
import sqlite3
from pathlib import Path
from typing import TypedDict
from app.core.config import settings

class Message(TypedDict):
    role: str
    content: str

class Memory(TypedDict):
    id: int
    fact: str
    created_at: str

def _connect() -> sqlite3.Connection:
    database = Path(settings.database_path)
    database.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(database, timeout=10)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_memory() -> None:
    """Create tables and migrate facts from the first memory version."""
    with _connect() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        connection.execute("""
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, id)
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS home_memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fact TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        old_table = connection.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='memories'"
        ).fetchone()
        if old_table:
            connection.execute("""
                INSERT OR IGNORE INTO home_memories (fact, created_at)
                SELECT fact, created_at FROM memories
            """)

def get_history(conversation_id: str, limit: int = 12) -> list[Message]:
    with _connect() as connection:
        rows = connection.execute("""
            SELECT role, content FROM (
                SELECT id, role, content FROM messages
                WHERE conversation_id = ? ORDER BY id DESC LIMIT ?
            ) ORDER BY id ASC
        """, (conversation_id, limit)).fetchall()
    return [{"role": row["role"], "content": row["content"]} for row in rows]

def get_full_history(conversation_id: str) -> list[Message]:
    with _connect() as connection:
        rows = connection.execute("""
            SELECT role, content FROM messages
            WHERE conversation_id = ? ORDER BY id ASC
        """, (conversation_id,)).fetchall()
    return [{"role": row["role"], "content": row["content"]} for row in rows]

def list_conversations() -> list[dict]:
    with _connect() as connection:
        rows = connection.execute("""
            SELECT m.conversation_id,
                   MAX(m.created_at) AS updated_at,
                   (SELECT content FROM messages first_user
                    WHERE first_user.conversation_id = m.conversation_id
                      AND first_user.role = 'user'
                    ORDER BY first_user.id ASC LIMIT 1) AS title
            FROM messages m
            GROUP BY m.conversation_id
            ORDER BY MAX(m.id) DESC
        """).fetchall()
    return [{
        "conversation_id": row["conversation_id"],
        "title": (row["title"] or "Nova conversa")[:70],
        "updated_at": row["updated_at"],
    } for row in rows]

def save_turn(conversation_id: str, user_message: str, assistant_message: str) -> None:
    with _connect() as connection:
        connection.executemany("""
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
        """, [
            (conversation_id, "user", user_message),
            (conversation_id, "assistant", assistant_message),
        ])

def save_memory(fact: str) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "INSERT OR IGNORE INTO home_memories (fact) VALUES (?)", (fact,)
        )
        return cursor.rowcount > 0

def get_memories() -> list[Memory]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT id, fact, created_at FROM home_memories ORDER BY id ASC"
        ).fetchall()
    return [{"id": row["id"], "fact": row["fact"], "created_at": row["created_at"]}
            for row in rows]

def delete_memory(fact: str) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM home_memories WHERE fact = ?", (fact,)
        )
        return cursor.rowcount > 0

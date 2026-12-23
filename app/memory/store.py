"""SQLite storage for conversation history and explicit long-term memories."""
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
    """Create conversation and long-term memory tables."""
    with _connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('user', 'assistant')),
                content TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_messages_conversation
            ON messages(conversation_id, id)
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                conversation_id TEXT NOT NULL,
                fact TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(conversation_id, fact)
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_memories_conversation
            ON memories(conversation_id, id)
            """
        )


def get_history(conversation_id: str, limit: int = 12) -> list[Message]:
    """Return the most recent messages in chronological order."""
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT role, content FROM (
                SELECT id, role, content
                FROM messages
                WHERE conversation_id = ?
                ORDER BY id DESC
                LIMIT ?
            )
            ORDER BY id ASC
            """,
            (conversation_id, limit),
        ).fetchall()
    return [{"role": row["role"], "content": row["content"]} for row in rows]


def save_turn(conversation_id: str, user_message: str, assistant_message: str) -> None:
    """Save a completed user/assistant exchange together."""
    with _connect() as connection:
        connection.executemany(
            """
            INSERT INTO messages (conversation_id, role, content)
            VALUES (?, ?, ?)
            """,
            [
                (conversation_id, "user", user_message),
                (conversation_id, "assistant", assistant_message),
            ],
        )


def save_memory(conversation_id: str, fact: str) -> bool:
    """Save a user-requested fact. Return False when it already exists."""
    with _connect() as connection:
        cursor = connection.execute(
            """
            INSERT OR IGNORE INTO memories (conversation_id, fact)
            VALUES (?, ?)
            """,
            (conversation_id, fact),
        )
        return cursor.rowcount > 0


def get_memories(conversation_id: str) -> list[Memory]:
    """Return saved facts for one conversation/browser identity."""
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT id, fact, created_at
            FROM memories
            WHERE conversation_id = ?
            ORDER BY id ASC
            """,
            (conversation_id,),
        ).fetchall()
    return [
        {"id": row["id"], "fact": row["fact"], "created_at": row["created_at"]}
        for row in rows
    ]


def delete_memory(conversation_id: str, fact: str) -> bool:
    """Delete one exact fact from the selected conversation."""
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM memories WHERE conversation_id = ? AND fact = ?",
            (conversation_id, fact),
        )
        return cursor.rowcount > 0

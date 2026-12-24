"""Persistent household actions: tasks and shopping list."""
import sqlite3
from pathlib import Path

from app.core.config import settings


def _connect():
    path = Path(settings.database_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(path, timeout=10)
    db.row_factory = sqlite3.Row
    return db


def initialize_house_actions() -> None:
    with _connect() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS house_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'done')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                completed_at TEXT
            )
        """)
        db.execute("""
            CREATE TABLE IF NOT EXISTS shopping_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL COLLATE NOCASE UNIQUE,
                status TEXT NOT NULL DEFAULT 'pending'
                    CHECK(status IN ('pending', 'bought')),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                bought_at TEXT
            )
        """)


def add_task(title: str) -> dict:
    title = title.strip()[:160]
    with _connect() as db:
        cur = db.execute("INSERT INTO house_tasks (title) VALUES (?)", (title,))
        row = db.execute("SELECT * FROM house_tasks WHERE id = ?", (cur.lastrowid,)).fetchone()
    return dict(row)


def list_tasks(status: str = "pending") -> list[dict]:
    with _connect() as db:
        rows = db.execute(
            "SELECT * FROM house_tasks WHERE status = ? ORDER BY id DESC", (status,)
        ).fetchall()
    return [dict(row) for row in rows]


def complete_task(query: str) -> dict | None:
    query = query.strip()
    with _connect() as db:
        row = db.execute(
            """SELECT * FROM house_tasks
               WHERE status = 'pending' AND lower(title) = lower(?)
               ORDER BY id DESC LIMIT 1""", (query,)
        ).fetchone()
        if row is None:
            matches = db.execute(
                """SELECT * FROM house_tasks
                   WHERE status = 'pending' AND lower(title) LIKE lower(?)
                   ORDER BY id DESC LIMIT 2""", (f"%{query}%",)
            ).fetchall()
            if len(matches) != 1:
                return None
            row = matches[0]
        db.execute(
            "UPDATE house_tasks SET status='done', completed_at=CURRENT_TIMESTAMP WHERE id=?",
            (row["id"],)
        )
        updated = db.execute("SELECT * FROM house_tasks WHERE id=?", (row["id"],)).fetchone()
    return dict(updated)


def add_shopping_item(name: str) -> tuple[dict, bool]:
    name = name.strip()[:120]
    with _connect() as db:
        existing = db.execute(
            "SELECT * FROM shopping_items WHERE name = ? COLLATE NOCASE", (name,)
        ).fetchone()
        if existing:
            if existing["status"] == "bought":
                db.execute(
                    "UPDATE shopping_items SET status='pending', bought_at=NULL WHERE id=?",
                    (existing["id"],)
                )
                created = True
            else:
                created = False
            row = db.execute("SELECT * FROM shopping_items WHERE id=?", (existing["id"],)).fetchone()
        else:
            cur = db.execute("INSERT INTO shopping_items (name) VALUES (?)", (name,))
            row = db.execute("SELECT * FROM shopping_items WHERE id=?", (cur.lastrowid,)).fetchone()
            created = True
    return dict(row), created


def list_shopping_items(status: str = "pending") -> list[dict]:
    with _connect() as db:
        rows = db.execute(
            "SELECT * FROM shopping_items WHERE status=? ORDER BY id ASC", (status,)
        ).fetchall()
    return [dict(row) for row in rows]


def mark_shopping_item_bought(query: str) -> dict | None:
    # Accept natural Portuguese phrasing such as "marque o leite como comprado".
    import re
    query = re.sub(r"^(?:o|a|os|as)\\s+", "", query.strip(), flags=re.IGNORECASE)
    with _connect() as db:
        row = db.execute(
            """SELECT * FROM shopping_items
               WHERE status='pending' AND name = ? COLLATE NOCASE LIMIT 1""", (query,)
        ).fetchone()
        if row is None:
            matches = db.execute(
                """SELECT * FROM shopping_items
                   WHERE status='pending' AND name LIKE ? COLLATE NOCASE
                   ORDER BY id LIMIT 2""", (f"%{query}%",)
            ).fetchall()
            if len(matches) != 1:
                return None
            row = matches[0]
        db.execute(
            "UPDATE shopping_items SET status='bought', bought_at=CURRENT_TIMESTAMP WHERE id=?",
            (row["id"],)
        )
        updated = db.execute("SELECT * FROM shopping_items WHERE id=?", (row["id"],)).fetchone()
    return dict(updated)

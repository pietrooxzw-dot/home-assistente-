"""SQLite storage for chat history, home memories and device action audit."""
import sqlite3
from pathlib import Path
from typing import TypedDict
from app.core.config import settings

class Message(TypedDict):
    role:str
    content:str
class Memory(TypedDict):
    id:int
    fact:str
    created_at:str

def _connect():
    database=Path(settings.database_path)
    database.parent.mkdir(parents=True,exist_ok=True)
    conn=sqlite3.connect(database,timeout=10)
    conn.row_factory=sqlite3.Row
    return conn

def initialize_memory():
    with _connect() as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS messages (id INTEGER PRIMARY KEY AUTOINCREMENT,conversation_id TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('user','assistant')),content TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_messages_conversation ON messages(conversation_id,id)")
        conn.execute("""CREATE TABLE IF NOT EXISTS home_memories (id INTEGER PRIMARY KEY AUTOINCREMENT,fact TEXT NOT NULL UNIQUE,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("""CREATE TABLE IF NOT EXISTS device_actions (id INTEGER PRIMARY KEY AUTOINCREMENT,entity_id TEXT NOT NULL,action TEXT NOT NULL,success INTEGER NOT NULL,result TEXT NOT NULL,created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        old=conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='memories'").fetchone()
        if old:
            conn.execute("INSERT OR IGNORE INTO home_memories (fact,created_at) SELECT fact,created_at FROM memories")

def get_history(conversation_id,limit=12):
    with _connect() as conn:
        rows=conn.execute("""SELECT role,content FROM (SELECT id,role,content FROM messages WHERE conversation_id=? ORDER BY id DESC LIMIT ?) ORDER BY id ASC""",(conversation_id,limit)).fetchall()
    return [{"role":r["role"],"content":r["content"]} for r in rows]
def get_full_history(conversation_id):
    with _connect() as conn:
        rows=conn.execute("SELECT role,content FROM messages WHERE conversation_id=? ORDER BY id ASC",(conversation_id,)).fetchall()
    return [{"role":r["role"],"content":r["content"]} for r in rows]
def list_conversations():
    with _connect() as conn:
        rows=conn.execute("""SELECT m.conversation_id,MAX(m.created_at) AS updated_at,(SELECT content FROM messages u WHERE u.conversation_id=m.conversation_id AND u.role='user' ORDER BY u.id LIMIT 1) AS title FROM messages m GROUP BY m.conversation_id ORDER BY MAX(m.id) DESC""").fetchall()
    return [{"conversation_id":r["conversation_id"],"title":(r["title"] or "Nova conversa")[:70],"updated_at":r["updated_at"]} for r in rows]
def save_turn(conversation_id,user_message,assistant_message):
    with _connect() as conn:
        conn.executemany("INSERT INTO messages (conversation_id,role,content) VALUES (?,?,?)",[(conversation_id,"user",user_message),(conversation_id,"assistant",assistant_message)])
def save_memory(fact):
    with _connect() as conn:
        cur=conn.execute("INSERT OR IGNORE INTO home_memories (fact) VALUES (?)",(fact,))
        return cur.rowcount>0
def get_memories():
    with _connect() as conn:
        rows=conn.execute("SELECT id,fact,created_at FROM home_memories ORDER BY id ASC").fetchall()
    return [{"id":r["id"],"fact":r["fact"],"created_at":r["created_at"]} for r in rows]
def delete_memory(fact):
    with _connect() as conn:
        cur=conn.execute("DELETE FROM home_memories WHERE fact=?",(fact,))
        return cur.rowcount>0
def save_action(entity_id,action,success,result):
    with _connect() as conn:
        conn.execute("INSERT INTO device_actions (entity_id,action,success,result) VALUES (?,?,?,?)",(entity_id,action,int(success),result[:2000]))
def get_recent_actions(limit=30):
    with _connect() as conn:
        rows=conn.execute("SELECT entity_id,action,success,result,created_at FROM device_actions ORDER BY id DESC LIMIT ?",(max(1,min(limit,100)),)).fetchall()
    return [{"entity_id":r["entity_id"],"action":r["action"],"success":bool(r["success"]),"result":r["result"],"created_at":r["created_at"]} for r in rows]

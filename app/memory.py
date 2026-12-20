import os
import sqlite3
import asyncio

DB_PATH = os.getenv("DB_PATH", "data/memory.sqlite3")
MAX_STORED = 200  # сколько сообщений хранить на пользователя


def _connect():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        """CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL)"""
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_user ON messages(user_id, id)")
    return conn


def _get(user_id: int, max_chars: int):
    conn = _connect()
    try:
        rows = conn.execute(
            "SELECT role, content FROM messages WHERE user_id=? ORDER BY id DESC LIMIT 60",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()
    result, total = [], 0
    for role, content in rows:  # от новых к старым
        total += len(content)
        if total > max_chars and result:
            break
        result.append({"role": role, "content": content})
    result.reverse()
    while result and result[0]["role"] != "user":  # диалог должен начинаться с вопроса
        result.pop(0)
    return result


def _add(user_id: int, question: str, answer: str):
    conn = _connect()
    try:
        with conn:
            conn.executemany(
                "INSERT INTO messages (user_id, role, content) VALUES (?, ?, ?)",
                [(user_id, "user", question), (user_id, "assistant", answer)],
            )
            conn.execute(
                "DELETE FROM messages WHERE user_id=? AND id NOT IN "
                "(SELECT id FROM messages WHERE user_id=? ORDER BY id DESC LIMIT ?)",
                (user_id, user_id, MAX_STORED),
            )
    finally:
        conn.close()


def _clear(user_id: int):
    conn = _connect()
    try:
        with conn:
            conn.execute("DELETE FROM messages WHERE user_id=?", (user_id,))
    finally:
        conn.close()


async def get_history(user_id: int, max_chars: int = 24000):
    return await asyncio.to_thread(_get, user_id, max_chars)


async def add_exchange(user_id: int, question: str, answer: str):
    await asyncio.to_thread(_add, user_id, question, answer)


async def clear_history(user_id: int):
    await asyncio.to_thread(_clear, user_id)
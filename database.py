"""Небольшая SQLite-база для истории сравнений."""
import os
import sqlite3
from config import DATABASE_PATH


def _connect():
    folder = os.path.dirname(DATABASE_PATH)
    if folder:
        os.makedirs(folder, exist_ok=True)
    return sqlite3.connect(DATABASE_PATH)


def init_db():
    with _connect() as con:
        con.execute("""
            CREATE TABLE IF NOT EXISTS comparisons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                first_name TEXT NOT NULL,
                second_name TEXT NOT NULL,
                first_unit_price REAL NOT NULL,
                second_unit_price REAL NOT NULL,
                unit TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)


def save_comparison(user_id, first, second, result):
    with _connect() as con:
        con.execute(
            """INSERT INTO comparisons
            (user_id, first_name, second_name, first_unit_price, second_unit_price, unit)
            VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, first.name, second.name, result["first_unit_price"],
             result["second_unit_price"], result["unit"])
        )


def get_history(user_id, limit=5):
    with _connect() as con:
        return con.execute(
            """SELECT first_name, second_name, first_unit_price,
            second_unit_price, unit, created_at FROM comparisons
            WHERE user_id = ? ORDER BY id DESC LIMIT ?""",
            (user_id, limit)
        ).fetchall()

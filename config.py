"""Настройки бота. Секреты берутся только из переменных окружения."""
import os

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
DATABASE_PATH = os.getenv("DATABASE_PATH", "data/umny_tsennik.sqlite3")

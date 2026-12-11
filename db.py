"""SQLite ile grup ayarları ve uyarı sayaçları."""
import sqlite3
from contextlib import closing

DEFAULT_WELCOME = "Hoş geldin {isim}! 👋 {grup} grubuna katıldığın için sevindik. Kurallar için /kurallar yaz."
DEFAULT_RULES = "Henüz kural belirlenmedi. Yöneticiler /kurallarayarla ile ekleyebilir."


class Database:
    def __init__(self, path: str = "bot.db"):
        self.path = path
        with closing(self._conn()) as c:
            c.executescript(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    chat_id INTEGER PRIMARY KEY,
                    welcome TEXT,
                    rules TEXT,
                    antilink INTEGER NOT NULL DEFAULT 0
                );
                CREATE TABLE IF NOT EXISTS warns (
                    chat_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    count INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (chat_id, user_id)
                );
                """
            )
            c.commit()

    def _conn(self):
        return sqlite3.connect(self.path)

    # ---- ayarlar ----
    def _ensure(self, c, chat_id):
        c.execute("INSERT OR IGNORE INTO settings (chat_id) VALUES (?)", (chat_id,))

    def get_setting(self, chat_id: int, field: str):
        assert field in ("welcome", "rules", "antilink")
        with closing(self._conn()) as c:
            row = c.execute(f"SELECT {field} FROM settings WHERE chat_id=?", (chat_id,)).fetchone()
        return row[0] if row else None

    def set_setting(self, chat_id: int, field: str, value):
        assert field in ("welcome", "rules", "antilink")
        with closing(self._conn()) as c:
            self._ensure(c, chat_id)
            c.execute(f"UPDATE settings SET {field}=? WHERE chat_id=?", (value, chat_id))
            c.commit()

    def welcome(self, chat_id: int) -> str:
        return self.get_setting(chat_id, "welcome") or DEFAULT_WELCOME

    def rules(self, chat_id: int) -> str:
        return self.get_setting(chat_id, "rules") or DEFAULT_RULES

    def antilink(self, chat_id: int) -> bool:
        return bool(self.get_setting(chat_id, "antilink"))

    # ---- uyarılar ----
    def add_warn(self, chat_id: int, user_id: int) -> int:
        with closing(self._conn()) as c:
            c.execute(
                "INSERT INTO warns (chat_id, user_id, count) VALUES (?, ?, 1) "
                "ON CONFLICT(chat_id, user_id) DO UPDATE SET count = count + 1",
                (chat_id, user_id),
            )
            c.commit()
            return c.execute(
                "SELECT count FROM warns WHERE chat_id=? AND user_id=?", (chat_id, user_id)
            ).fetchone()[0]

    def get_warns(self, chat_id: int, user_id: int) -> int:
        with closing(self._conn()) as c:
            row = c.execute(
                "SELECT count FROM warns WHERE chat_id=? AND user_id=?", (chat_id, user_id)
            ).fetchone()
        return row[0] if row else 0

    def reset_warns(self, chat_id: int, user_id: int):
        with closing(self._conn()) as c:
            c.execute("DELETE FROM warns WHERE chat_id=? AND user_id=?", (chat_id, user_id))
            c.commit()

import aiosqlite
from datetime import datetime, timedelta

from config import DB_PATH  # путь берётся из env (DB_PATH) или локально по умолчанию


async def init_db():
    """Создаёт таблицу заявок, если её ещё нет."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id            INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id       INTEGER NOT NULL,
                username      TEXT,
                full_name     TEXT,
                mc_nick       TEXT NOT NULL,
                tg_user       TEXT NOT NULL,
                ds_nick       TEXT,
                reason        TEXT NOT NULL,
                age           INTEGER NOT NULL,
                call_name     TEXT NOT NULL,
                gameplay      TEXT NOT NULL,
                status        TEXT NOT NULL DEFAULT 'pending',
                admin_msg_id  INTEGER,
                created_at    TEXT NOT NULL,
                reviewed_at   TEXT
            )
        """)
        await db.execute(
            "CREATE INDEX IF NOT EXISTS idx_user_id ON applications(user_id)"
        )
        await db.commit()


async def create_application(data: dict) -> int:
    """Сохраняет новую заявку и возвращает её ID."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """INSERT INTO applications
               (user_id, username, full_name, mc_nick, tg_user, ds_nick,
                reason, age, call_name, gameplay, status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
            (
                data["user_id"],
                data["username"],
                data["full_name"],
                data["mc_nick"],
                data["tg_user"],
                data["ds_nick"],
                data["reason"],
                data["age"],
                data["call_name"],
                data["gameplay"],
                datetime.utcnow().isoformat(),
            ),
        )
        await db.commit()
        return cur.lastrowid


async def set_admin_msg_id(app_id: int, msg_id: int):
    """Запоминает ID сообщения у админа (для последующего edit_text)."""
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE applications SET admin_msg_id=? WHERE id=?",
            (msg_id, app_id),
        )
        await db.commit()


async def set_status(app_id: int, status: str) -> dict | None:
    """Меняет статус заявки и возвращает её данные (или None, если не найдена)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM applications WHERE id=?", (app_id,)
        ) as cur:
            row = await cur.fetchone()
        if not row:
            return None
        await db.execute(
            "UPDATE applications SET status=?, reviewed_at=? WHERE id=?",
            (status, datetime.utcnow().isoformat(), app_id),
        )
        await db.commit()
        return dict(row)


async def has_recent_application(user_id: int, hours: int = 24) -> bool:
    """True, если за последние N часов уже была заявка от этого user_id."""
    since = (datetime.utcnow() - timedelta(hours=hours)).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT 1 FROM applications WHERE user_id=? AND created_at>=? LIMIT 1",
            (user_id, since),
        ) as cur:
            return await cur.fetchone() is not None


async def get_application(app_id: int) -> dict | None:
    """Возвращает заявку по ID (или None)."""
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM applications WHERE id=?", (app_id,)
        ) as cur:
            row = await cur.fetchone()
            return dict(row) if row else None

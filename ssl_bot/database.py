import aiosqlite
from datetime import datetime, timezone

DB_PATH = "monitor.db"


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                warn_days INTEGER DEFAULT 14,
                check_interval INTEGER DEFAULT 60,
                is_active INTEGER DEFAULT 1
            )
        """)
        # Безпечно додаємо колонку is_active, якщо база вже існувала раніше
        async with db.execute("PRAGMA table_info(users)") as cursor:
            columns = [row[1] for row in await cursor.fetchall()]
        if "is_active" not in columns:
            await db.execute("ALTER TABLE users ADD COLUMN is_active INTEGER DEFAULT 1")

        await db.execute("""
            CREATE TABLE IF NOT EXISTS sites (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                domain TEXT NOT NULL,
                last_status TEXT DEFAULT 'pending',
                days_left INTEGER,
                https_redirect INTEGER DEFAULT 0,
                last_checked TEXT,
                UNIQUE(user_id, domain)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                domain TEXT NOT NULL,
                status TEXT NOT NULL,
                details TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        await db.commit()


async def ensure_user(user_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id) VALUES (?)",
            (user_id,),
        )
        await db.commit()


async def set_user_active(user_id: int, is_active: bool) -> None:
    await ensure_user(user_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET is_active = ? WHERE user_id = ?",
            (int(is_active), user_id),
        )
        await db.commit()


async def get_settings(user_id: int) -> dict:
    await ensure_user(user_id)
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT warn_days, check_interval FROM users WHERE user_id = ?",
            (user_id,),
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row)


async def update_setting(user_id: int, field: str, value: int) -> None:
    if field not in ("warn_days", "check_interval"):
        raise ValueError("Недопустиме поле налаштувань")
    await ensure_user(user_id)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            f"UPDATE users SET {field} = ? WHERE user_id = ?",
            (value, user_id),
        )
        await db.commit()


async def add_site(user_id: int, domain: str) -> int | None:
    await ensure_user(user_id)
    async with aiosqlite.connect(DB_PATH) as db:
        try:
            cursor = await db.execute(
                "INSERT INTO sites (user_id, domain) VALUES (?, ?)",
                (user_id, domain),
            )
            await db.commit()
            return cursor.lastrowid
        except aiosqlite.IntegrityError:
            return None


async def get_user_sites(user_id: int) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM sites WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        ) as cursor:
            return [dict(row) for row in await cursor.fetchall()]


async def get_site_by_id(site_id: int, user_id: int) -> dict | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT * FROM sites WHERE id = ? AND user_id = ?",
            (site_id, user_id),
        ) as cursor:
            row = await cursor.fetchone()
            return dict(row) if row else None


async def delete_site(site_id: int, user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cursor = await db.execute(
            "DELETE FROM sites WHERE id = ? AND user_id = ?",
            (site_id, user_id),
        )
        await db.commit()
        return cursor.rowcount > 0


async def update_site_result(
    site_id: int,
    user_id: int,
    domain: str,
    status: str,
    days_left: int | None,
    https_redirect: bool,
    details: str,
) -> None:
    now = datetime.now(timezone.utc).isoformat()
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            UPDATE sites
            SET last_status = ?, days_left = ?, https_redirect = ?, last_checked = ?
            WHERE id = ?
            """,
            (status, days_left, int(https_redirect), now, site_id),
        )
        await db.execute(
            """
            INSERT INTO history (user_id, domain, status, details, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, domain, status, details, now),
        )
        await db.commit()


async def get_stats(user_id: int) -> dict:
    sites = await get_user_sites(user_id)
    total = len(sites)
    ok = sum(1 for s in sites if s["last_status"] == "ok")
    warning = sum(1 for s in sites if s["last_status"] == "warning")
    error = sum(1 for s in sites if s["last_status"] == "error")
    no_redirect = sum(1 for s in sites if s["last_checked"] and not s["https_redirect"])
    return {
        "total": total,
        "ok": ok,
        "warning": warning,
        "error": error,
        "no_redirect": no_redirect,
    }


async def get_history(user_id: int, limit: int = 10) -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT domain, status, details, created_at
            FROM history
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (user_id, limit),
        ) as cursor:
            return [dict(row) for row in await cursor.fetchall()]


async def get_all_sites_with_settings() -> list[dict]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("""
            SELECT s.*, u.warn_days, u.check_interval
            FROM sites s
            JOIN users u ON s.user_id = u.user_id
            WHERE u.is_active = 1
        """) as cursor:
            return [dict(row) for row in await cursor.fetchall()]
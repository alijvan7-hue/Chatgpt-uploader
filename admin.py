import aiosqlite
from datetime import datetime
from config import DB_PATH, OWNER_ID, MAIN_CHANNEL_ID, MAIN_CHANNEL_USERNAME


class Database:
    def __init__(self, path: str = DB_PATH):
        self.path = path

    async def init(self):
        async with aiosqlite.connect(self.path) as db:
            await db.executescript("""
            PRAGMA journal_mode=WAL;

            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                is_banned INTEGER DEFAULT 0,
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS admins (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                added_at TEXT
            );

            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                file_unique_id TEXT,
                storage_message_id INTEGER NOT NULL,
                file_name TEXT,
                file_size INTEGER DEFAULT 0,
                created_at TEXT,
                uploader_id INTEGER,
                link TEXT
            );

            CREATE TABLE IF NOT EXISTS channels (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                channel_id INTEGER,
                username TEXT,
                title TEXT,
                invite_link TEXT,
                created_at TEXT
            );

            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            """)

            await db.execute(
                "INSERT OR IGNORE INTO admins(user_id, username, added_at) VALUES(?,?,?)",
                (OWNER_ID, "OWNER", datetime.utcnow().isoformat())
            )

            await db.execute(
                "INSERT OR IGNORE INTO settings(key, value) VALUES(?,?)",
                ("force_join_enabled", "1")
            )

            await db.execute(
                """
                INSERT OR IGNORE INTO channels(channel_id, username, title, invite_link, created_at)
                VALUES(?,?,?,?,?)
                """,
                (
                    MAIN_CHANNEL_ID,
                    MAIN_CHANNEL_USERNAME,
                    "کانال اصلی",
                    f"https://t.me/{MAIN_CHANNEL_USERNAME.replace('@', '')}",
                    datetime.utcnow().isoformat()
                )
            )

            await db.commit()

    async def add_user(self, user):
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                INSERT OR IGNORE INTO users(user_id, username, full_name, created_at)
                VALUES(?,?,?,?)
                """,
                (
                    user.id,
                    user.username,
                    user.full_name,
                    datetime.utcnow().isoformat()
                )
            )
            await db.commit()

    async def is_banned(self, user_id: int) -> bool:
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT is_banned FROM users WHERE user_id=?", (user_id,))
            row = await cur.fetchone()
            return bool(row and row[0])

    async def ban_user(self, user_id: int):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("UPDATE users SET is_banned=1 WHERE user_id=?", (user_id,))
            await db.commit()

    async def unban_user(self, user_id: int):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("UPDATE users SET is_banned=0 WHERE user_id=?", (user_id,))
            await db.commit()

    async def is_admin(self, user_id: int) -> bool:
        if user_id == OWNER_ID:
            return True
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT 1 FROM admins WHERE user_id=?", (user_id,))
            return await cur.fetchone() is not None

    async def add_admin(self, user_id: int, username: str | None = None):
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "INSERT OR IGNORE INTO admins(user_id, username, added_at) VALUES(?,?,?)",
                (user_id, username, datetime.utcnow().isoformat())
            )
            await db.commit()

    async def remove_admin(self, user_id: int):
        if user_id == OWNER_ID:
            return
        async with aiosqlite.connect(self.path) as db:
            await db.execute("DELETE FROM admins WHERE user_id=?", (user_id,))
            await db.commit()

    async def list_admins(self):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT user_id, username, added_at FROM admins ORDER BY added_at DESC")
            return await cur.fetchall()

    async def add_file(self, file_unique_id, storage_message_id, file_name, file_size, uploader_id, link):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute(
                """
                INSERT INTO files(file_unique_id, storage_message_id, file_name, file_size, created_at, uploader_id, link)
                VALUES(?,?,?,?,?,?,?)
                """,
                (
                    file_unique_id,
                    storage_message_id,
                    file_name,
                    file_size,
                    datetime.utcnow().isoformat(),
                    uploader_id,
                    link
                )
            )
            await db.commit()
            return cur.lastrowid

    async def update_file_link(self, file_id: int, link: str):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("UPDATE files SET link=? WHERE id=?", (link, file_id))
            await db.commit()

    async def get_file(self, file_id: int):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute(
                """
                SELECT id, file_unique_id, storage_message_id, file_name, file_size, created_at, uploader_id, link
                FROM files WHERE id=?
                """,
                (file_id,)
            )
            return await cur.fetchone()

    async def list_files(self, limit=20, offset=0):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute(
                """
                SELECT id, file_name, file_size, created_at
                FROM files ORDER BY id DESC LIMIT ? OFFSET ?
                """,
                (limit, offset)
            )
            return await cur.fetchall()

    async def delete_file(self, file_id: int):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("DELETE FROM files WHERE id=?", (file_id,))
            await db.commit()

    async def search_files(self, q: str):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute(
                """
                SELECT id, file_name, file_size, created_at
                FROM files
                WHERE file_name LIKE ? OR CAST(id AS TEXT)=?
                ORDER BY id DESC LIMIT 30
                """,
                (f"%{q}%", q)
            )
            return await cur.fetchall()

    async def all_users(self):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT user_id FROM users WHERE is_banned=0")
            return await cur.fetchall()

    async def stats(self):
        async with aiosqlite.connect(self.path) as db:
            data = {}
            for name, query in {
                "users": "SELECT COUNT(*) FROM users",
                "files": "SELECT COUNT(*) FROM files",
                "admins": "SELECT COUNT(*) FROM admins",
                "banned": "SELECT COUNT(*) FROM users WHERE is_banned=1",
            }.items():
                cur = await db.execute(query)
                data[name] = (await cur.fetchone())[0]

            cur = await db.execute("SELECT value FROM settings WHERE key='force_join_enabled'")
            row = await cur.fetchone()
            data["force_join_enabled"] = row[0] == "1"
            return data

    async def force_join_enabled(self) -> bool:
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute("SELECT value FROM settings WHERE key='force_join_enabled'")
            row = await cur.fetchone()
            return bool(row and row[0] == "1")

    async def set_force_join(self, enabled: bool):
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                "INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)",
                ("force_join_enabled", "1" if enabled else "0")
            )
            await db.commit()

    async def add_channel(self, channel_id: int, username: str, title: str, invite_link: str):
        async with aiosqlite.connect(self.path) as db:
            await db.execute(
                """
                INSERT INTO channels(channel_id, username, title, invite_link, created_at)
                VALUES(?,?,?,?,?)
                """,
                (channel_id, username, title, invite_link, datetime.utcnow().isoformat())
            )
            await db.commit()

    async def list_channels(self):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute(
                "SELECT id, channel_id, username, title, invite_link FROM channels ORDER BY id DESC"
            )
            return await cur.fetchall()

    async def remove_channel(self, channel_db_id: int):
        async with aiosqlite.connect(self.path) as db:
            await db.execute("DELETE FROM channels WHERE id=?", (channel_db_id,))
            await db.commit()

    async def get_user(self, user_id: int):
        async with aiosqlite.connect(self.path) as db:
            cur = await db.execute(
                "SELECT user_id, username, full_name, is_banned, created_at FROM users WHERE user_id=?",
                (user_id,)
            )
            return await cur.fetchone()

"""Async MySQL adapter used by the bot's database service functions.

The cursor intentionally exposes the subset of sqlite3's API used by core.py.
Query results are kept in a ContextVar, so simultaneous VK handlers do not
overwrite each other's result sets.
"""

from __future__ import annotations

import asyncio
import contextvars
import re
from typing import Any, Sequence

import asyncmy


from .settings import MySQLSettings, create_mysql_ssl_context


CHAT_TABLE_COLUMNS = {
    "permissions": ("user_id", "level"),
    "nicks": ("user_id", "nick"),
    "banwords": ("banword",),
    "warns": ("user_id", "count", "moder", "reason", "date", "date_string"),
    "mutes": ("user_id", "moder", "reason", "date", "date_string", "time"),
    "bans": ("user_id", "moder", "reason", "date", "date_string"),
    "messages": ("user_id", "date", "date_string", "message_id", "cmid"),
    "warnhistory": ("user_id", "count", "moder", "reason", "date", "date_string"),
    "punishments": ("user_id", "date"),
}
CHAT_TABLE_PATTERN = re.compile(
    rf"\b({'|'.join(CHAT_TABLE_COLUMNS)})_(\d+)\b", re.IGNORECASE
)


def normalize_chat_query(query: str) -> str | None:
    """Map legacy per-chat table SQL to normalized tables with chat_id."""
    match = CHAT_TABLE_PATTERN.search(query)
    if not match:
        return query
    table = match.group(1).lower()
    chat_id = int(match.group(2))
    if query.lstrip().upper().startswith("CREATE TABLE"):
        return None

    legacy_table = match.group(0)
    columns = CHAT_TABLE_COLUMNS[table]
    normalized = re.sub(
        rf"(?i)SELECT\s+\*\s+FROM\s+{re.escape(legacy_table)}",
        f"SELECT {', '.join(columns)} FROM {table}",
        query,
        count=1,
    )
    normalized = re.sub(
        rf"\b{re.escape(legacy_table)}\b", table, normalized, flags=re.IGNORECASE
    )

    if normalized.lstrip().upper().startswith("INSERT"):
        normalized = re.sub(
            rf"(?i)INSERT\s+INTO\s+{table}\s+VALUES\s*\(",
            f"INSERT INTO {table} (chat_id, {', '.join(columns)}) VALUES ({chat_id}, ",
            normalized,
            count=1,
        )
        return normalized

    if re.search(r"(?i)\bWHERE\b", normalized):
        return re.sub(
            r"(?i)\bWHERE\b",
            f"WHERE chat_id = {chat_id} AND ",
            normalized,
            count=1,
        )

    boundary = re.search(r"(?i)\s+(ORDER\s+BY|LIMIT)\b", normalized)
    predicate = f" WHERE chat_id = {chat_id}"
    if boundary:
        return normalized[:boundary.start()] + predicate + normalized[boundary.start():]
    return normalized.rstrip().rstrip(";") + predicate


class MySQLCursor:
    def __init__(self, database: "MySQLDatabase") -> None:
        self._database = database
        self._result = contextvars.ContextVar(
            f"mysql_result_{id(self)}", default=((), 0)
        )

    async def execute(
        self, query: str, parameters: Sequence[Any] | None = None
    ) -> int:
        pool = await self._database.get_pool()
        normalized_query = normalize_chat_query(query)
        if normalized_query is None:
            self._result.set(((), 0))
            return 0
        mysql_query = normalized_query.replace("?", "%s")

        async with pool.acquire() as connection:
            async with connection.cursor() as cursor:
                await cursor.execute(mysql_query, parameters)
                rows = await cursor.fetchall() if cursor.description else ()
                rowcount = cursor.rowcount

        self._result.set((tuple(rows), 0))
        return rowcount

    async def fetchone(self) -> tuple[Any, ...] | None:
        rows, index = self._result.get()
        if index >= len(rows):
            return None
        self._result.set((rows, index + 1))
        return rows[index]

    async def fetchall(self) -> list[tuple[Any, ...]]:
        rows, index = self._result.get()
        self._result.set((rows, len(rows)))
        return list(rows[index:])


class MySQLDatabase:
    def __init__(self, settings: MySQLSettings) -> None:
        self.settings = settings
        self._pool: asyncmy.Pool | None = None
        self._pool_lock = asyncio.Lock()

    def cursor(self) -> MySQLCursor:
        return MySQLCursor(self)

    async def get_pool(self) -> asyncmy.Pool:
        if self._pool is not None:
            return self._pool

        async with self._pool_lock:
            if self._pool is None:
                settings = self.settings
                self._pool = await asyncmy.create_pool(
                    host=settings.host,
                    port=settings.port,
                    user=settings.user,
                    password=settings.password,
                    db=settings.database,
                    charset="utf8mb4",
                    autocommit=True,
                    minsize=settings.minsize,
                    maxsize=settings.maxsize,
                    pool_recycle=300,
                    connect_timeout=15,
                    ssl=create_mysql_ssl_context(settings),
                )
                await self._create_base_schema()
        return self._pool

    async def _create_base_schema(self) -> None:
        if self._pool is None:
            raise RuntimeError("MySQL pool is not initialized")

        statements = (
            """
            CREATE TABLE IF NOT EXISTS chats (
                chat_id BIGINT,
                peer_id BIGINT,
                owner_id BIGINT,
                welcome_text TEXT,
                in_pull BIGINT,
                invite_kick BIGINT,
                leave_kick BIGINT,
                `filter` BIGINT,
                antiflood BIGINT,
                silence BIGINT,
                is_synced BIGINT NOT NULL DEFAULT 0,
                chat_type VARCHAR(16) NOT NULL DEFAULT 'helper',
                chat_title VARCHAR(255) NOT NULL DEFAULT 'Беседа'
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
            """,
            """
            CREATE TABLE IF NOT EXISTS global_managers (
                user_id BIGINT,
                level BIGINT
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
            """,
            """CREATE TABLE IF NOT EXISTS permissions (
                chat_id BIGINT NOT NULL, user_id BIGINT, level BIGINT,
                INDEX idx_permissions_chat_user (chat_id, user_id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS nicks (
                chat_id BIGINT NOT NULL, user_id BIGINT, nick TEXT,
                INDEX idx_nicks_chat_user (chat_id, user_id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS banwords (
                chat_id BIGINT NOT NULL, banword TEXT,
                INDEX idx_banwords_chat (chat_id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS warns (
                chat_id BIGINT NOT NULL, user_id BIGINT, count BIGINT, moder BIGINT,
                reason TEXT, date DOUBLE, date_string TEXT,
                INDEX idx_warns_chat_user (chat_id, user_id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS mutes (
                chat_id BIGINT NOT NULL, user_id BIGINT, moder TEXT, reason TEXT,
                date DOUBLE, date_string TEXT, time BIGINT,
                INDEX idx_mutes_chat_user (chat_id, user_id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS bans (
                chat_id BIGINT NOT NULL, user_id BIGINT, moder BIGINT, reason TEXT,
                date DOUBLE, date_string TEXT,
                INDEX idx_bans_chat_user (chat_id, user_id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS messages (
                chat_id BIGINT NOT NULL, user_id BIGINT, date DOUBLE, date_string TEXT,
                message_id BIGINT, cmid BIGINT,
                INDEX idx_messages_chat_user (chat_id, user_id),
                INDEX idx_messages_chat_date (chat_id, date)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS warnhistory (
                chat_id BIGINT NOT NULL, user_id BIGINT, count BIGINT, moder BIGINT,
                reason TEXT, date DOUBLE, date_string TEXT,
                INDEX idx_warnhistory_chat_user (chat_id, user_id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS punishments (
                chat_id BIGINT NOT NULL, user_id BIGINT, date TEXT,
                INDEX idx_punishments_chat_user (chat_id, user_id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS server_bans (
                owner_id BIGINT NOT NULL, server_id BIGINT NOT NULL,
                user_id BIGINT, moder_id BIGINT,
                reason TEXT, date DOUBLE, date_string TEXT,
                INDEX idx_server_bans_scope_user (owner_id, server_id, user_id)
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS schema_migrations (
                source_table VARCHAR(128) PRIMARY KEY,
                migrated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
            """CREATE TABLE IF NOT EXISTS user_profiles (
                user_id BIGINT PRIMARY KEY,
                first_name VARCHAR(255) NOT NULL,
                last_name VARCHAR(255) NOT NULL,
                updated_at DOUBLE NOT NULL
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci""",
        )
        async with self._pool.acquire() as connection:
            async with connection.cursor() as cursor:
                for statement in statements:
                    table_match = re.search(
                        r"(?i)CREATE\s+TABLE\s+IF\s+NOT\s+EXISTS\s+`?([a-z0-9_]+)`?",
                        statement,
                    )
                    if table_match:
                        await cursor.execute("SHOW TABLES LIKE %s", (table_match.group(1),))
                        if await cursor.fetchone() is not None:
                            continue
                    await cursor.execute(statement)
                await cursor.execute("SHOW COLUMNS FROM chats LIKE 'chat_type'")
                if await cursor.fetchone() is None:
                    await cursor.execute(
                        "ALTER TABLE chats ADD COLUMN chat_type VARCHAR(16) "
                        "NOT NULL DEFAULT 'helper'"
                    )
                await cursor.execute("SHOW COLUMNS FROM chats LIKE 'is_synced'")
                if await cursor.fetchone() is None:
                    # Existing installations were already active before this
                    # staged activation flow was introduced.
                    await cursor.execute(
                        "ALTER TABLE chats ADD COLUMN is_synced BIGINT NOT NULL DEFAULT 1"
                    )
                await cursor.execute("SHOW COLUMNS FROM chats LIKE 'chat_title'")
                if await cursor.fetchone() is None:
                    await cursor.execute(
                        "ALTER TABLE chats ADD COLUMN chat_title VARCHAR(255) "
                        "NOT NULL DEFAULT 'Беседа'"
                    )
                await self._ensure_performance_indexes(cursor)
                await self._migrate_legacy_chat_tables(connection, cursor)

    async def _ensure_performance_indexes(self, cursor) -> None:
        indexes = (
            ("chats", "idx_chats_chat_id", "chat_id"),
            ("chats", "idx_chats_owner_server_type", "owner_id, in_pull, chat_type"),
            ("global_managers", "idx_global_managers_user", "user_id"),
            ("bans", "idx_bans_user_chat", "user_id, chat_id"),
            ("messages", "idx_messages_user_chat_date", "user_id, chat_id, date"),
            ("server_bans", "idx_server_bans_user_scope", "user_id, owner_id, server_id"),
        )
        for table, index_name, columns in indexes:
            await cursor.execute(
                f"SHOW INDEX FROM `{table}` WHERE Key_name = %s",
                (index_name,),
            )
            if await cursor.fetchone() is None:
                await cursor.execute(
                    f"ALTER TABLE `{table}` ADD INDEX `{index_name}` ({columns})"
                )

    async def _migrate_legacy_chat_tables(self, connection, cursor) -> None:
        """Move table_name_<chat_id> data once, then remove the legacy table."""
        await cursor.execute("SHOW TABLES")
        table_names = [row[0] for row in await cursor.fetchall()]
        for source_table in table_names:
            match = CHAT_TABLE_PATTERN.fullmatch(str(source_table))
            if not match:
                continue
            base_table = match.group(1).lower()
            chat_id = int(match.group(2))
            columns = CHAT_TABLE_COLUMNS[base_table]
            await cursor.execute(
                "SELECT 1 FROM schema_migrations WHERE source_table = %s",
                (source_table,),
            )
            migrated = await cursor.fetchone() is not None
            if not migrated:
                quoted_source = f"`{source_table}`"
                column_list = ", ".join(f"`{column}`" for column in columns)
                try:
                    print(f"Migrating legacy table {source_table} -> {base_table}")
                    await connection.begin()
                    await cursor.execute(
                        f"INSERT INTO `{base_table}` (`chat_id`, {column_list}) "
                        f"SELECT %s, {column_list} FROM {quoted_source}",
                        (chat_id,),
                    )
                    await cursor.execute(
                        "INSERT INTO schema_migrations (source_table) VALUES (%s)",
                        (source_table,),
                    )
                    await connection.commit()
                    print(f"Migrated legacy table {source_table}")
                except Exception:
                    await connection.rollback()
                    raise
            await cursor.execute(f"DROP TABLE IF EXISTS `{source_table}`")

    async def commit(self) -> None:
        # Every statement is committed by the pool (autocommit=True). Keeping
        # this method preserves the existing function flow in main.py.
        return None

    async def close(self) -> None:
        if self._pool is not None:
            self._pool.close()
            await self._pool.wait_closed()
            self._pool = None

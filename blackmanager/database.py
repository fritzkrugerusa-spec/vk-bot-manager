"""Async MySQL adapter used by the bot's database service functions.

The cursor intentionally exposes the subset of sqlite3's API used by core.py.
Query results are kept in a ContextVar, so simultaneous VK handlers do not
overwrite each other's result sets.
"""

from __future__ import annotations

import asyncio
import contextvars
from typing import Any, Sequence

import asyncmy


from .settings import MySQLSettings, create_mysql_ssl_context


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
        mysql_query = query.replace("?", "%s")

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
                silence BIGINT
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
            """,
            """
            CREATE TABLE IF NOT EXISTS global_managers (
                user_id BIGINT,
                level BIGINT
            ) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
            """,
        )
        async with self._pool.acquire() as connection:
            async with connection.cursor() as cursor:
                for statement in statements:
                    await cursor.execute(statement)

    async def commit(self) -> None:
        # Every statement is committed by the pool (autocommit=True). Keeping
        # this method preserves the existing function flow in main.py.
        return None

    async def close(self) -> None:
        if self._pool is not None:
            self._pool.close()
            await self._pool.wait_closed()
            self._pool = None

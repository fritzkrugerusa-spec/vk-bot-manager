"""Copy every table and row from database.db to MySQL."""

from __future__ import annotations

import argparse
import asyncio
import re
import sqlite3
from pathlib import Path
from typing import Any

import asyncmy

from blackmanager.settings import create_mysql_ssl_context, load_mysql_settings


IDENTIFIER = re.compile(r"^[A-Za-z0-9_]+$")


def quote_identifier(value: str) -> str:
    if not IDENTIFIER.fullmatch(value):
        raise ValueError(f"Unsupported SQL identifier: {value!r}")
    return f"`{value}`"


def mysql_type(sqlite_type: str, values: list[Any] | None = None) -> str:
    declared = sqlite_type.upper()
    if "INT" in declared:
        if values and any(
            isinstance(value, float) and not value.is_integer()
            for value in values
            if value is not None
        ):
            return "DOUBLE"
        return "BIGINT"
    if any(part in declared for part in ("REAL", "FLOA", "DOUB")):
        return "DOUBLE"
    if "BLOB" in declared:
        return "LONGBLOB"
    return "TEXT"


async def migrate(sqlite_path: Path, replace: bool) -> None:
    settings = load_mysql_settings()

    source = sqlite3.connect(sqlite_path)
    source.row_factory = sqlite3.Row
    server_connection = await asyncmy.connect(
        host=settings.host,
        port=settings.port,
        user=settings.user,
        password=settings.password,
        db=settings.database,
        charset="utf8mb4",
        autocommit=True,
        ssl=create_mysql_ssl_context(settings),
    )

    try:
        async with server_connection.cursor() as cursor:
            tables = source.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type = 'table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
            ).fetchall()

            for table_row in tables:
                table = table_row[0]
                quoted_table = quote_identifier(table)
                columns = source.execute(
                    f"PRAGMA table_info({quoted_table})"
                ).fetchall()
                if not columns:
                    continue
                rows = source.execute(f"SELECT * FROM {quoted_table}").fetchall()

                await cursor.execute("SHOW TABLES LIKE %s", (table,))
                table_exists = await cursor.fetchone() is not None
                if table_exists and replace:
                    await cursor.execute(f"DROP TABLE {quoted_table}")
                    table_exists = False
                elif table_exists:
                    await cursor.execute(f"SELECT COUNT(*) FROM {quoted_table}")
                    existing_count = (await cursor.fetchone())[0]
                    if existing_count:
                        raise RuntimeError(
                            f"MySQL table {table!r} already contains data. "
                            "Use --replace only after checking your backup."
                        )

                if not table_exists:
                    definitions = ", ".join(
                        f"{quote_identifier(column[1])} "
                        f"{mysql_type(column[2], [row[index] for row in rows])}"
                        for index, column in enumerate(columns)
                    )
                    await cursor.execute(
                        f"CREATE TABLE {quoted_table} ({definitions}) "
                        "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
                    )

                if rows:
                    column_names = ", ".join(
                        quote_identifier(column[1]) for column in columns
                    )
                    placeholders = ", ".join(["%s"] * len(columns))
                    await cursor.executemany(
                        f"INSERT INTO {quoted_table} ({column_names}) "
                        f"VALUES ({placeholders})",
                        [tuple(row) for row in rows],
                    )
                print(f"{table}: copied {len(rows)} rows")
    finally:
        source.close()
        server_connection.close()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Migrate all BlackManager Lite data from SQLite to MySQL"
    )
    parser.add_argument("--sqlite", type=Path, default=Path("database.db"))
    parser.add_argument(
        "--replace",
        action="store_true",
        help="drop same-named MySQL tables before copying",
    )
    return parser.parse_args()


if __name__ == "__main__":
    arguments = parse_args()
    asyncio.run(migrate(arguments.sqlite, arguments.replace))

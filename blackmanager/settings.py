"""Validated application settings loaded from one environment file."""

from __future__ import annotations

import os
import ssl
from dataclasses import dataclass
from urllib.parse import unquote, urlparse

from dotenv import load_dotenv


TRUE_VALUES = {"1", "true", "yes", "on", "required"}


@dataclass(frozen=True)
class MySQLSettings:
    host: str
    port: int
    user: str
    password: str
    database: str
    minsize: int
    maxsize: int
    ssl_enabled: bool
    ssl_ca: str | None


@dataclass(frozen=True)
class AppSettings:
    bot_token: str
    nicks_max: int
    nonick_max: int
    info_text: str
    mysql: MySQLSettings


def _env(*names: str) -> str | None:
    for name in names:
        value = os.getenv(name)
        if value is not None and value.strip():
            return value.strip()
    return None


def _positive_int(name: str, value: str | int, minimum: int = 1) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{name} must be an integer") from error
    if parsed < minimum:
        raise ValueError(f"{name} must be at least {minimum}")
    return parsed


def _mysql_from_url(url: str) -> tuple[str, int, str, str, str]:
    parsed = urlparse(url)
    if parsed.scheme not in {"mysql", "mysql+asyncmy"}:
        raise ValueError("MYSQL_PUBLIC_URL must start with mysql://")
    if not all((parsed.hostname, parsed.port, parsed.username, parsed.path.lstrip("/"))):
        raise ValueError("MYSQL_PUBLIC_URL is incomplete")
    return (
        parsed.hostname,
        parsed.port,
        unquote(parsed.username),
        unquote(parsed.password or ""),
        unquote(parsed.path.lstrip("/")),
    )


def load_mysql_settings() -> MySQLSettings:
    load_dotenv(override=False)

    # Render is outside Railway's private network, therefore its public TCP
    # proxy URL must take precedence over Railway's private MYSQL_URL.
    mysql_url = _env("MYSQL_PUBLIC_URL", "MYSQL_URL")
    if mysql_url:
        host, port, user, password, database = _mysql_from_url(mysql_url)
    else:
        host = _env("MYSQL_HOST", "MYSQLHOST") or "127.0.0.1"
        port = _positive_int(
            "MYSQL_PORT",
            _env("MYSQL_PORT", "MYSQLPORT") or 3306,
        )
        user = _env("MYSQL_USER", "MYSQLUSER") or "root"
        password = _env("MYSQL_PASSWORD", "MYSQLPASSWORD") or ""
        database = _env("MYSQL_DATABASE", "MYSQLDATABASE") or "railway"

    if "://" in host or "/" in host:
        raise ValueError("MYSQL_HOST must be a hostname without a scheme or path")
    if os.getenv("RENDER") and host.endswith(".railway.internal"):
        raise ValueError(
            "Render cannot use Railway's private MYSQL_URL; set MYSQL_PUBLIC_URL"
        )
    if not user or not database:
        raise ValueError("MySQL user and database must not be empty")

    minsize = _positive_int(
        "MYSQL_POOL_MIN_SIZE",
        _env("MYSQL_POOL_MIN_SIZE") or 1,
    )
    maxsize = _positive_int(
        "MYSQL_POOL_MAX_SIZE",
        _env("MYSQL_POOL_MAX_SIZE") or 5,
    )
    if maxsize < minsize:
        raise ValueError("MYSQL_POOL_MAX_SIZE must be >= MYSQL_POOL_MIN_SIZE")

    ssl_ca = _env("MYSQL_SSL_CA")
    ssl_value = str(_env("MYSQL_SSL") or "false").lower()
    return MySQLSettings(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
        minsize=minsize,
        maxsize=maxsize,
        ssl_enabled=bool(ssl_ca) or ssl_value in TRUE_VALUES,
        ssl_ca=ssl_ca,
    )


def load_app_settings(require_bot_token: bool = True) -> AppSettings:
    load_dotenv(override=False)
    bot_token = _env("BOT_TOKEN") or ""
    if require_bot_token and not bot_token:
        raise RuntimeError("Set BOT_TOKEN in the environment")

    return AppSettings(
        bot_token=bot_token,
        nicks_max=_positive_int("NICKS_MAX", _env("NICKS_MAX") or 20),
        nonick_max=_positive_int("NONICK_MAX", _env("NONICK_MAX") or 20),
        info_text=_env("INFO_TEXT") or "Официальные ресурсы проекта пока не настроены.",
        mysql=load_mysql_settings(),
    )


def create_mysql_ssl_context(settings: MySQLSettings) -> ssl.SSLContext | None:
    if not settings.ssl_enabled:
        return None
    return ssl.create_default_context(cafile=settings.ssl_ca)

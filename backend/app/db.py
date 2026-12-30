"""Async database engine.

Production: Lakebase (Postgres). Every *new* pooled connection mints a fresh OAuth token, so
connections opened after the ~1h token expiry still work. Free Edition compute scales to zero,
so the first connect after idle is retried a few times.

Tests: set a `sqlite+aiosqlite` URL. SQLite has no schemas, so the `matchmaker` schema is
translated away, and foreign keys are switched on (SQLite ignores them by default).
"""

import asyncio
import ssl
from functools import lru_cache

import asyncpg
from databricks.sdk.errors import DatabricksError
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app import deep_health
from app.config import settings
from app.models import SCHEMA

CONNECT_ATTEMPTS = 4
CONNECT_RETRY_SECONDS = 3.0


async def _mint_password() -> str:
    """A local PGPASSWORD, or a fresh OAuth token.

    Databricks SDK errors (token endpoint down, deadline exceeded, ...) are mapped here, at the
    database boundary, to a plain ConnectionError: the SDK message is dropped (`from None`)
    because it may echo hosts or credentials, and the API turns ConnectionError into a 503.
    """
    if settings.pgpassword:
        return settings.pgpassword
    try:
        return await asyncio.to_thread(deep_health._lakebase_token)
    except DatabricksError:
        raise ConnectionError("database credential unavailable") from None


async def _connect_lakebase() -> asyncpg.Connection:
    for attempt in range(1, CONNECT_ATTEMPTS + 1):
        try:
            password = await _mint_password()
            return await asyncpg.connect(
                host=settings.pghost,
                port=settings.pgport,
                database=settings.pgdatabase,
                user=settings.pguser,
                password=password,
                ssl=ssl.create_default_context(),  # verifies cert chain and hostname
                timeout=30,
            )
        except (OSError, TimeoutError, asyncpg.CannotConnectNowError):  # database still waking up
            if attempt == CONNECT_ATTEMPTS:
                raise
            await asyncio.sleep(CONNECT_RETRY_SECONDS)
    raise AssertionError("unreachable")  # keeps the return type honest for type checkers


def make_engine(url: str | None = None) -> AsyncEngine:
    url = url or settings.database_url
    if not url:
        return create_async_engine(
            "postgresql+asyncpg://", async_creator=_connect_lakebase, pool_pre_ping=True
        )
    engine = create_async_engine(url)
    if url.startswith("sqlite"):

        @event.listens_for(engine.sync_engine, "connect")
        def _foreign_keys_on(dbapi_connection, _record) -> None:
            dbapi_connection.execute("PRAGMA foreign_keys=ON")

        return engine.execution_options(schema_translate_map={SCHEMA: None})
    return engine


@lru_cache
def get_engine() -> AsyncEngine:
    return make_engine()

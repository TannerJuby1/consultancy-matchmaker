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
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app import deep_health
from app.config import settings
from app.models import SCHEMA

CONNECT_ATTEMPTS = 4
CONNECT_RETRY_SECONDS = 3.0


async def _connect_lakebase() -> asyncpg.Connection:
    for attempt in range(1, CONNECT_ATTEMPTS + 1):
        try:
            # Local dev may set PGPASSWORD; otherwise mint a short-lived OAuth token.
            password = settings.pgpassword or await asyncio.to_thread(deep_health._lakebase_token)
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

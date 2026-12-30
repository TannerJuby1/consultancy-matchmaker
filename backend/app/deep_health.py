"""Deep health: prove each backing service is reachable with read-only calls.

Each boundary (Lakebase, SQL warehouse, UC Volume) is probed independently, so one failure
never hides the others. Responses carry only the exception *class name*, never its message,
because messages from drivers can echo hosts, paths or tokens.

The Lakebase probe deliberately uses a raw asyncpg connection, not the app's SQLAlchemy engine
or session: it must still be able to report on Lakebase when the app's own engine is broken.

Dependency note: `databricks-sql-connector` (>=4.11, version pinned in uv.lock) is the official
Databricks driver for SQL warehouses; Step 7's analytics layer reuses it. It pulls in `thrift`
and `pyjwt` transitively.
"""

import asyncio
import ssl
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated, Literal

import asyncpg
from databricks import sql as dbsql
from databricks.sdk import WorkspaceClient
from databricks.sdk.core import Config
from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.config import settings

Probe = Callable[[], Awaitable[None]]

# A stopped Free Edition warehouse can take a while to start; cap the wait.
DEFAULT_TIMEOUT_SECONDS = 90.0


class NotConfigured(Exception):
    """A setting the probe needs is missing (reported as detail 'not_configured')."""


class ComponentHealth(BaseModel):
    status: Literal["ok", "error"]
    detail: str | None = None  # error class name or "timeout"; never a message


class DeepHealth(BaseModel):
    status: Literal["ok", "degraded"]
    lakebase: ComponentHealth
    warehouse: ComponentHealth
    volume: ComponentHealth


@dataclass(frozen=True)
class Probes:
    lakebase: Probe
    warehouse: Probe
    volume: Probe


async def _check(probe: Probe, timeout_seconds: float) -> ComponentHealth:
    try:
        await asyncio.wait_for(probe(), timeout=timeout_seconds)
    except TimeoutError:
        return ComponentHealth(status="error", detail="timeout")
    except NotConfigured:
        return ComponentHealth(status="error", detail="not_configured")
    except Exception as exc:  # noqa: BLE001 - any failure is reported, never raised
        return ComponentHealth(status="error", detail=type(exc).__name__)
    return ComponentHealth(status="ok")


async def run_deep_health(
    probes: Probes, timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS
) -> DeepHealth:
    lakebase, warehouse, volume = await asyncio.gather(
        _check(probes.lakebase, timeout_seconds),
        _check(probes.warehouse, timeout_seconds),
        _check(probes.volume, timeout_seconds),
    )
    all_ok = all(c.status == "ok" for c in (lakebase, warehouse, volume))
    return DeepHealth(
        status="ok" if all_ok else "degraded",
        lakebase=lakebase,
        warehouse=warehouse,
        volume=volume,
    )


# --- Real probes (they talk to Databricks, so they are exercised by the deployed check) ---


def _client() -> WorkspaceClient:
    # Picks up app credentials when deployed, or the CLI profile / env vars locally.
    # Real HTTP timeouts so a stuck call frees its worker thread instead of piling up.
    cfg = Config(
        profile=settings.databricks_config_profile or None,
        http_timeout_seconds=30,
        retry_timeout_seconds=30,
    )
    return WorkspaceClient(config=cfg)


def _lakebase_token() -> str:
    if not settings.pgendpoint:
        raise NotConfigured
    cred = _client().postgres.generate_database_credential(endpoint=settings.pgendpoint)
    return cred.token


async def probe_lakebase() -> None:
    token = await asyncio.to_thread(_lakebase_token)
    conn = await asyncpg.connect(
        host=settings.pghost,
        port=settings.pgport,
        database=settings.pgdatabase,
        user=settings.pguser,
        password=token,
        ssl=ssl.create_default_context(),  # verifies cert chain and hostname
        timeout=30,
    )
    try:
        await conn.fetchval("SELECT 1")
    finally:
        await conn.close()


def _warehouse_select_one() -> None:
    cfg = _client().config
    with (
        dbsql.connect(
            server_hostname=cfg.host.removeprefix("https://"),
            http_path=f"/sql/1.0/warehouses/{settings.warehouse_id}",
            credentials_provider=lambda: cfg.authenticate,
            _socket_timeout=60,
            _retry_stop_after_attempts_duration=60,
        ) as conn,
        conn.cursor() as cursor,
    ):
        cursor.execute("SELECT 1")
        cursor.fetchall()


async def probe_warehouse() -> None:
    await asyncio.to_thread(_warehouse_select_one)


def _volume_path() -> str:
    # The app resource gives "catalog.schema.volume"; the Files API wants a /Volumes path.
    name = settings.volume_full_name
    return name if name.startswith("/") else "/Volumes/" + name.replace(".", "/")


def _list_volume() -> None:
    next(iter(_client().files.list_directory_contents(_volume_path())), None)


async def probe_volume() -> None:
    await asyncio.to_thread(_list_volume)


def get_probes() -> Probes:
    return Probes(lakebase=probe_lakebase, warehouse=probe_warehouse, volume=probe_volume)


router = APIRouter(prefix="/health", tags=["health"])


@router.get(
    "/deep",
    response_model=DeepHealth,
    status_code=200,
    summary="Check Lakebase, warehouse and Volume",
)
async def deep_health(probes: Annotated[Probes, Depends(get_probes)]) -> DeepHealth:
    return await run_deep_health(probes)

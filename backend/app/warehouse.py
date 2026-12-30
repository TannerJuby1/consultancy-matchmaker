"""Read the three gold analytics tables through the Databricks SQL warehouse.

One small boundary: `Warehouse.gold(table)` returns rows as dicts. Routers depend on it through
`get_warehouse`, so tests swap in a fake. Safety rules:
- only the three fixed gold table names are allowed; no request data ever reaches the SQL;
- the schema (`catalog.schema`) comes from settings and is *bound* with
  `IDENTIFIER(:schema || '.table')`, never formatted into the SQL text;
- any failure (cold warehouse, timeout, auth, driver error) becomes `WarehouseUnavailable`, which
  carries no message: driver errors can echo hosts, paths or tokens, so only the class name is
  logged.

Connection recipe is the same as `deep_health`: the Databricks SDK config (CLI profile locally,
the app identity when deployed) supplies the credentials, and the blocking connector call runs in
a worker thread so the event loop is never blocked.
"""

import asyncio
import logging
import re
from concurrent.futures import ThreadPoolExecutor
from typing import Any

from databricks import sql as dbsql

from app.config import settings
from app.deep_health import _client

logger = logging.getLogger(__name__)

# A stopped Free Edition warehouse can take a while to start. The page retries on 503, so a
# bounded wait here is friendlier than a request that hangs.
QUERY_TIMEOUT_SECONDS = 60.0

# The only tables that may be queried, with the columns each exposes (in SELECT order).
GOLD_COLUMNS: dict[str, tuple[str, ...]] = {
    "gold_skill_coverage": ("skill", "office", "consultant_count", "avg_proficiency"),
    "gold_skill_demand_supply": ("skill", "request_count", "supply_count"),
    "gold_collab_flow": ("requester_office", "expert_office", "status", "request_count"),
}
GOLD_TABLES = frozenset(GOLD_COLUMNS)

_NAME = r"\w+"

# Warehouse calls get their own few threads. A stalled call (cold warehouse, dead network) then
# can never use up the default executor that the Lakebase token mint and other work share.
_executor = ThreadPoolExecutor(max_workers=4, thread_name_prefix="warehouse")


class WarehouseUnavailable(Exception):
    """The warehouse could not answer. Deliberately has no message (see module docstring)."""


def schema_from_volume(volume_full_name: str) -> str:
    """`catalog.schema.volume` or `/Volumes/catalog/schema/volume[/...]` -> `catalog.schema`."""
    name = volume_full_name.strip()
    if name.startswith("/Volumes/"):
        parts = name.removeprefix("/Volumes/").split("/")
        valid = len(parts) >= 3
    else:
        parts = name.split(".")
        valid = len(parts) == 3
    if not valid or not all(re.fullmatch(_NAME, p) for p in parts):
        raise ValueError("volume name must look like catalog.schema.volume")
    return f"{parts[0]}.{parts[1]}"


def _execute(sql: str, schema: str) -> list[tuple]:
    cfg = _client().config
    with (
        dbsql.connect(
            server_hostname=cfg.host.removeprefix("https://"),
            http_path=f"/sql/1.0/warehouses/{settings.warehouse_id}",
            credentials_provider=lambda: cfg.authenticate,
            _socket_timeout=QUERY_TIMEOUT_SECONDS,
            _retry_stop_after_attempts_duration=QUERY_TIMEOUT_SECONDS,
        ) as conn,
        conn.cursor() as cursor,
    ):
        cursor.execute(sql, {"schema": schema})
        return [tuple(row) for row in cursor.fetchall()]


class Warehouse:
    async def gold(self, table: str) -> list[dict[str, Any]]:
        if table not in GOLD_COLUMNS:
            raise ValueError(f"{table!r} is not an allowed gold table")
        columns = GOLD_COLUMNS[table]
        sql = f"SELECT {', '.join(columns)} FROM IDENTIFIER(:schema || '.{table}')"
        try:
            schema = schema_from_volume(settings.volume_full_name)
            if not settings.warehouse_id:
                raise ValueError("WAREHOUSE_ID is not set")
            loop = asyncio.get_running_loop()
            rows = await asyncio.wait_for(
                loop.run_in_executor(_executor, _execute, sql, schema),
                timeout=QUERY_TIMEOUT_SECONDS,
            )
            # strict zip: a row of the wrong width is a failure here, not a silent truncation.
            return [dict(zip(columns, row, strict=True)) for row in rows]
        except Exception as exc:  # noqa: BLE001 - every failure becomes one sanitized error
            logger.warning("warehouse unavailable: %s", type(exc).__name__)
            raise WarehouseUnavailable from None


_warehouse = Warehouse()


def get_warehouse() -> Warehouse:
    """FastAPI dependency; tests override it with a fake that has the same `gold` method."""
    return _warehouse

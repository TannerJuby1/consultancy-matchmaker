"""Manual seed: `make seed` (or `uv run python -m app.seed`). Never run at startup.

Idempotent: inside ONE transaction it creates the schema/tables if missing, deletes every row
(children first), loads the canonical dataset, then (Postgres only) grants the deployed app's
role read access. A failure rolls everything back, so the database is never left half-loaded.
`create_all` instead of migrations is noted tech debt.

Why the grant: whoever runs the seed owns the tables, and the deployed app runs as a different
role (its service principal), which cannot read them until it is granted access.
"""

import asyncio

from sqlalchemy import text
from sqlalchemy.engine import Dialect
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.schema import CreateSchema

from app.config import settings
from app.db import make_engine
from app.generate import generate, me_from_settings
from app.models import SCHEMA, Base


def grant_statements(dialect: Dialect, role: str) -> list[str]:
    """SQL that lets `role` read the schema. Empty on non-Postgres or when no role is set."""
    if dialect.name != "postgresql" or not role:
        return []
    quoted = dialect.identifier_preparer.quote_identifier(role)  # always quoted, quotes escaped
    return [
        f"GRANT USAGE ON SCHEMA {SCHEMA} TO {quoted}",
        f"GRANT SELECT ON ALL TABLES IN SCHEMA {SCHEMA} TO {quoted}",
    ]


async def seed(
    engine: AsyncEngine, app_role: str = "", me: tuple[str, str] | None = None
) -> dict[str, int]:
    data = generate(me)
    async with engine.begin() as conn:
        if engine.dialect.name == "postgresql":
            await conn.execute(CreateSchema(SCHEMA, if_not_exists=True))
        await conn.run_sync(Base.metadata.create_all)
        for table in reversed(Base.metadata.sorted_tables):  # children first
            await conn.execute(table.delete())
        for table in Base.metadata.sorted_tables:  # parents first
            await conn.execute(table.insert(), data[table.name])
        for statement in grant_statements(engine.dialect, app_role):
            await conn.execute(text(statement))
    return {table.name: len(data[table.name]) for table in Base.metadata.sorted_tables}


async def main() -> None:
    engine = make_engine()
    if engine.dialect.name == "postgresql" and not settings.app_role:
        print("Note: APP_ROLE is not set, so the deployed app role was NOT granted access.")
    me = me_from_settings()
    print("Seeding your identity onto consultant 60." if me else "No SEED_ME_*: canonical names.")
    try:
        counts = await seed(engine, settings.app_role, me)
    finally:
        await engine.dispose()
    for name, count in counts.items():
        print(f"{name}: {count}")


if __name__ == "__main__":
    asyncio.run(main())

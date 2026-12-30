from datetime import date

import pytest
from sqlalchemy import func, insert, select, update
from sqlalchemy.dialects import postgresql, sqlite
from sqlalchemy.exc import IntegrityError

from app.db import make_engine
from app.generate import generate
from app.models import Base
from app.seed import grant_statements, seed


@pytest.fixture
async def engine(tmp_path):
    eng = make_engine(f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")
    yield eng
    await eng.dispose()


def _t(name: str):
    return Base.metadata.tables[f"matchmaker.{name}"]


async def _counts(engine) -> dict[str, int]:
    async with engine.connect() as conn:
        return {
            table.name: (await conn.execute(select(func.count()).select_from(table))).scalar_one()
            for table in Base.metadata.tables.values()
        }


async def _sample(engine, name: str) -> dict:
    async with engine.connect() as conn:
        row = (await conn.execute(select(_t(name)).limit(1))).mappings().one()
    return {k: v for k, v in row.items() if k != "id"}


async def _dump(engine) -> dict[str, list[dict]]:
    """Full table contents, so tests compare values and not only counts."""
    async with engine.connect() as conn:
        return {
            table.name: [
                dict(r) for r in (await conn.execute(select(table).order_by("id"))).mappings()
            ]
            for table in Base.metadata.tables.values()
        }


def _naive(rows: list[dict]) -> list[dict]:
    # SQLite hands timestamps back without tzinfo; Postgres keeps it.
    return [
        {k: v.replace(tzinfo=None) if hasattr(v, "tzinfo") else v for k, v in r.items()}
        for r in rows
    ]


def test_models_cover_the_seven_entities_in_schema_matchmaker():
    tables = Base.metadata.tables.values()
    assert {t.name for t in tables} == {
        "consultant",
        "skill",
        "consultant_skill",
        "client",
        "project",
        "assignment",
        "request",
    }
    assert {t.schema for t in tables} == {"matchmaker"}


async def test_seed_loads_the_generated_rows_and_reports_counts(engine):
    expected = {name: len(rows) for name, rows in generate().items()}
    assert await seed(engine) == expected
    assert await _counts(engine) == expected


async def test_seed_twice_leaves_the_same_row_counts(engine):
    first = await seed(engine)
    before = await _counts(engine)
    assert await seed(engine) == first
    assert await _counts(engine) == before


async def test_failed_seed_rolls_back_and_keeps_the_previous_data(engine, monkeypatch):
    await seed(engine)
    before = await _dump(engine)
    broken = generate()
    broken["request"][0]["expert_id"] = 99999  # dangling FK
    monkeypatch.setattr("app.seed.generate", lambda me=None: broken)
    with pytest.raises(IntegrityError):
        await seed(engine)
    assert await _dump(engine) == before


async def test_seed_persists_the_generated_values(engine):
    await seed(engine)
    dumped = await _dump(engine)
    for name, rows in generate().items():
        assert dumped[name] == _naive(rows)
    first = generate()["consultant"][0]
    assert (dumped["consultant"][0]["email"], dumped["consultant"][0]["office"]) == (
        first["email"],
        first["office"],
    )
    responded = [r for r in dumped["request"] if r["status"] != "open"]
    assert responded and all(r["responded_at"] >= r["created_at"] for r in responded)


async def test_reseed_restores_edited_and_deleted_rows(engine):
    await seed(engine)
    original = await _dump(engine)
    async with engine.begin() as conn:
        await conn.execute(
            update(_t("consultant"))
            .where(_t("consultant").c.id == 1)
            .values(office="India", name="Edited")
        )
        await conn.execute(_t("request").delete().where(_t("request").c.id == 1))
    assert await _dump(engine) != original
    await seed(engine)
    assert await _dump(engine) == original


@pytest.mark.parametrize(
    ("table", "override"),
    [
        ("consultant_skill", {"proficiency": 6}),
        ("consultant_skill", {"proficiency": 0}),
        ("consultant_skill", {"years_experience": -1}),
        ("request", {"kind": "workshop"}),
        ("request", {"status": "pending"}),
        ("assignment", {"allocation_pct": 101}),
        ("assignment", {"allocation_pct": -1}),
        ("assignment", {"start_date": date(2030, 1, 2), "end_date": date(2030, 1, 1)}),
        ("consultant", {"office": "UK", "email": "new.person@example.com"}),
    ],
)
async def test_check_constraints_reject_bad_rows(engine, table, override):
    await seed(engine)
    values = await _sample(engine, table)
    if table == "consultant_skill":
        # a fresh pair, so only the CHECK (not the primary key) can reject the row
        async with engine.begin() as conn:
            values["skill_id"] = (
                await conn.execute(
                    insert(_t("skill")).values(name="Brand New Skill").returning(_t("skill").c.id)
                )
            ).scalar_one()
    values.update(override)
    with pytest.raises(IntegrityError):
        async with engine.begin() as conn:
            await conn.execute(insert(_t(table)).values(**values))


async def test_unique_email_skill_name_and_skill_pair(engine):
    await seed(engine)
    consultant = await _sample(engine, "consultant")
    skill = await _sample(engine, "skill")
    pair = await _sample(engine, "consultant_skill")
    for table, values in (("consultant", consultant), ("skill", skill), ("consultant_skill", pair)):
        with pytest.raises(IntegrityError):
            async with engine.begin() as conn:
                await conn.execute(insert(_t(table)).values(**values))


async def test_deleting_a_client_with_projects_is_blocked(engine):
    await seed(engine)
    async with engine.connect() as conn:
        client_id = (await conn.execute(select(_t("project").c.client_id).limit(1))).scalar_one()
    with pytest.raises(IntegrityError):
        async with engine.begin() as conn:
            await conn.execute(_t("client").delete().where(_t("client").c.id == client_id))


async def test_deleting_a_consultant_who_made_a_request_is_blocked(engine):
    await seed(engine)
    async with engine.connect() as conn:
        requester = (await conn.execute(select(_t("request").c.requester_id).limit(1))).scalar_one()
    with pytest.raises(IntegrityError):
        async with engine.begin() as conn:
            await conn.execute(_t("consultant").delete().where(_t("consultant").c.id == requester))


async def test_deleting_a_consultant_cascades_to_their_skills_and_assignments(engine):
    await seed(engine)
    consultant = await _sample(engine, "consultant")
    skill_id = (await _sample(engine, "consultant_skill"))["skill_id"]
    assignment = await _sample(engine, "assignment")
    consultant["email"] = "cascade.test@example.com"
    async with engine.begin() as conn:
        new_id = (
            await conn.execute(
                insert(_t("consultant")).values(**consultant).returning(_t("consultant").c.id)
            )
        ).scalar_one()
        await conn.execute(
            insert(_t("consultant_skill")).values(
                consultant_id=new_id, skill_id=skill_id, proficiency=3, years_experience=2
            )
        )
        await conn.execute(
            insert(_t("assignment")).values(**{**assignment, "consultant_id": new_id})
        )
    before = await _counts(engine)
    async with engine.begin() as conn:
        await conn.execute(_t("consultant").delete().where(_t("consultant").c.id == new_id))
    after = await _counts(engine)
    assert after["consultant"] == before["consultant"] - 1
    assert after["consultant_skill"] == before["consultant_skill"] - 1
    assert after["assignment"] == before["assignment"] - 1


def test_grant_statements_quote_the_role_for_postgres_only():
    pg = postgresql.dialect()
    role = "1234-abcd-uuid"
    assert grant_statements(pg, role) == [
        'GRANT USAGE ON SCHEMA matchmaker TO "1234-abcd-uuid"',
        'GRANT SELECT ON ALL TABLES IN SCHEMA matchmaker TO "1234-abcd-uuid"',
    ]
    hostile = grant_statements(pg, 'x"; DROP SCHEMA matchmaker CASCADE; --')
    assert all(s.endswith('TO "x""; DROP SCHEMA matchmaker CASCADE; --"') for s in hostile)


def test_no_grants_for_sqlite_or_an_empty_role():
    assert grant_statements(sqlite.dialect(), "some-role") == []
    assert grant_statements(postgresql.dialect(), "") == []


async def test_seed_with_an_app_role_still_works_on_sqlite(engine):
    assert await seed(engine, app_role="some-role") == {n: len(r) for n, r in generate().items()}


async def test_seed_with_me_stores_only_the_identity_difference(engine):
    me = ("Test Person", "test.person@example.com")
    expected = {name: len(rows) for name, rows in generate().items()}
    assert await seed(engine, me=me) == expected  # counts unchanged
    dumped = await _dump(engine)
    plain = generate()
    mine = dumped["consultant"][59]
    assert (mine["id"], mine["name"], mine["email"]) == (60, "Test Person", me[1])
    assert mine["office"] == plain["consultant"][59]["office"]
    assert dumped["consultant"][:59] == plain["consultant"][:59]
    assert dumped["consultant_skill"] == plain["consultant_skill"]
    assert dumped["assignment"] == plain["assignment"]


async def test_seeding_again_without_me_restores_the_canonical_identity(engine):
    await seed(engine, me=("Test Person", "test.person@example.com"))
    await seed(engine)
    assert (await _dump(engine))["consultant"][59] == generate()["consultant"][59]

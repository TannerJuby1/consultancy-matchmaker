"""Check that the pipeline's silver tables equal the canonical dataset (read-only).

Run after the pipeline has processed the uploaded extracts:

    cd backend && uv run python ../scripts/verify_silver.py [--schema catalog.schema]

It queries the silver tables through the SQL warehouse (same connector and login as the app's
deep health check), compares them with `generate()` by natural keys (emails, skill names,
project name + client, ...), and checks that `silver_rejects` holds exactly the rows the extract
generator planted. Exits 1 and says what differs if anything does. Without --schema and
WAREHOUSE_ID it asks the bundle (`databricks bundle summary`).
"""

import argparse
import re
import sys
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.extracts import ExtractStats, expected_stats, natural_keys  # noqa: E402
from app.generate import generate, me_from_settings  # noqa: E402


def _t(table: str) -> str:
    """A table in the schema passed as the bound parameter :schema (catalog.schema)."""
    return f"IDENTIFIER(:schema || '.{table}')"


# One query per silver table, selecting the same columns, in the same order, as
# app.extracts.natural_keys. The schema is a bound parameter, never part of the SQL text.
# Parents are LEFT JOINed on purpose: a silver row whose parent is missing must come back (with
# NULLs) and fail the comparison, not be hidden by an inner join.
QUERIES: dict[str, str] = {
    "consultant": (
        "SELECT email, full_name, office, timezone, work_start_hour, work_end_hour "
        f"FROM {_t('silver_consultant')}"
    ),
    "skill": f"SELECT skill_name FROM {_t('silver_skill')}",
    "consultant_skill": (
        "SELECT c.email, cs.skill_name, cs.proficiency, cs.years_experience "
        f"FROM {_t('silver_consultant_skill')} cs "
        f"LEFT JOIN {_t('silver_consultant')} c ON c.emp_id = cs.emp_id"
    ),
    "client": f"SELECT client_name FROM {_t('silver_client')}",
    "project": f"SELECT project_name, client_name FROM {_t('silver_project')}",
    "assignment": (
        "SELECT c.email, p.project_name, a.role, a.start_date, a.end_date, a.allocation_pct "
        f"FROM {_t('silver_assignment')} a "
        f"LEFT JOIN {_t('silver_consultant')} c ON c.emp_id = a.emp_id "
        f"LEFT JOIN {_t('silver_project')} p ON p.project_id = a.project_id"
    ),
    "request": (
        "SELECT requester_email, expert_email, skill_name, kind, created_at, status, responded_at "
        f"FROM {_t('silver_request')}"
    ),
    "rejects": f"SELECT request_id, reason FROM {_t('silver_rejects')}",
    "bronze_survey_rows": f"SELECT count(*) FROM {_t('bronze_survey')}",
    "silver_consultant_skill_rows": f"SELECT count(*) FROM {_t('silver_consultant_skill')}",
    "gold_skill_coverage_rows": f"SELECT count(*) FROM {_t('gold_skill_coverage')}",
    "gold_skill_demand_supply_requests": (
        f"SELECT coalesce(sum(request_count), 0) FROM {_t('gold_skill_demand_supply')}"
    ),
    "gold_collab_flow_requests": (
        f"SELECT coalesce(sum(request_count), 0) FROM {_t('gold_collab_flow')}"
    ),
}
SILVER_TABLES = [
    "consultant", "skill", "consultant_skill", "client", "project", "assignment", "request",
]  # fmt: skip
MAX_SHOWN = 5

RunQuery = Callable[[str, dict[str, str]], list[tuple]]  # (sql, bound parameters) -> rows


@dataclass
class Report:
    lines: list[str] = field(default_factory=list)  # progress, always printed
    problems: list[str] = field(default_factory=list)  # empty means silver equals canonical


def check_schema_name(name: str) -> str:
    """Only `catalog.schema` made of word characters may be put into SQL text."""
    if not re.fullmatch(r"\w+\.\w+", name):
        raise ValueError(f"schema must look like catalog.schema, got {name!r}")
    return name


def _normalize(value: object) -> object:
    # The connector may return timestamps timezone-aware; canonical keys are naive UTC.
    if isinstance(value, datetime) and value.tzinfo is not None:
        return value.astimezone(UTC).replace(tzinfo=None)
    return value


def _diff(table: str, actual: Counter, expected: Counter) -> list[str]:
    missing, extra = expected - actual, actual - expected
    problems = []
    for label, rows in (("missing from silver", missing), ("unexpected in silver", extra)):
        if rows:
            shown = "; ".join(str(r) for r in list(rows.elements())[:MAX_SHOWN])
            problems.append(f"{table}: {sum(rows.values())} row(s) {label}, e.g. {shown}")
    return problems


REDACTED = "<seed-identity>"


def _redact(text: str, secrets: tuple[str, ...]) -> str:
    for secret in secrets:
        if secret:
            text = re.sub(re.escape(secret), REDACTED, text, flags=re.IGNORECASE)
    return text


def verify(
    run: RunQuery,
    schema: str,
    data: dict[str, list[dict]],
    stats: ExtractStats,
    redact: tuple[str, ...] = (),
) -> Report:
    """Compare silver with `data`. Any value in `redact` (the seed name and email) is replaced by
    a placeholder in the problems, so a mismatch never prints personal data."""
    report = _verify(run, schema, data, stats)
    report.problems = [_redact(p, redact) for p in report.problems]
    return report


def _verify(
    run: RunQuery, schema: str, data: dict[str, list[dict]], stats: ExtractStats
) -> Report:
    check_schema_name(schema)
    report = Report()
    fetch = lambda name: run(QUERIES[name], {"schema": schema})  # noqa: E731

    canonical = natural_keys(data)
    for table in SILVER_TABLES:
        actual = Counter(tuple(_normalize(v) for v in row) for row in fetch(table))
        expected = canonical[table]
        report.lines.append(
            f"{table}: {sum(actual.values())} silver rows, {sum(expected.values())} canonical"
        )
        report.problems += _diff(table, actual, expected)

    rejects = Counter(tuple(r) for r in fetch("rejects"))
    expected_rejects = Counter(stats.rejects)
    report.lines.append(
        f"silver_rejects: {sum(rejects.values())} rows, expected {stats.reject_count} "
        f"({dict(stats.reject_reasons)})"
    )
    if sum(rejects.values()) != stats.reject_count:
        report.problems.append(
            f"silver_rejects has {sum(rejects.values())} rows, expected {stats.reject_count}"
        )
    if any(not reason for _, reason in rejects):
        report.problems.append("silver_rejects has rows without a reason")
    report.problems += _diff("silver_rejects (request_id, reason)", rejects, expected_rejects)

    bronze = fetch("bronze_survey_rows")[0][0]
    kept = fetch("silver_consultant_skill_rows")[0][0]
    report.lines.append(
        f"observed stale survey rows dropped: {bronze - kept} (expected {stats.stale_survey_rows})"
    )
    if bronze - kept != stats.stale_survey_rows:
        report.problems.append(
            f"observed {bronze - kept} stale survey rows dropped "
            f"(bronze {bronze} - silver {kept}), expected {stats.stale_survey_rows}"
        )

    n_requests = len(data["request"])
    gold_rows = fetch("gold_skill_coverage_rows")[0][0]
    report.lines.append(f"gold_skill_coverage: {gold_rows} rows")
    if gold_rows == 0:
        report.problems.append("gold_skill_coverage is empty")
    for name, table in (
        ("gold_skill_demand_supply_requests", "gold_skill_demand_supply"),
        ("gold_collab_flow_requests", "gold_collab_flow"),
    ):
        total = fetch(name)[0][0]
        report.lines.append(f"{table}: request_count sums to {total}")
        if total != n_requests:
            report.problems.append(f"{table} request_count sums to {total}, expected {n_requests}")
    return report


def _warehouse_runner(warehouse_id: str) -> tuple[RunQuery, Callable[[], None]]:
    # Same connection recipe as app.deep_health (login from the CLI profile); imported lazily so
    # the unit tests never load the Databricks drivers.
    from databricks import sql as dbsql

    from app.deep_health import _client

    cfg = _client().config
    conn = dbsql.connect(
        server_hostname=cfg.host.removeprefix("https://"),
        http_path=f"/sql/1.0/warehouses/{warehouse_id}",
        credentials_provider=lambda: cfg.authenticate,
    )

    def run(sql: str, params: dict[str, str]) -> list[tuple]:
        with conn.cursor() as cursor:
            cursor.execute(sql, params)
            return [tuple(r) for r in cursor.fetchall()]

    return run, conn.close


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare silver tables with the canonical data")
    parser.add_argument("--schema", help="catalog.schema holding the tables (default: bundle)")
    parser.add_argument("--warehouse-id", help="SQL warehouse id (default: WAREHOUSE_ID or bundle)")
    args = parser.parse_args(argv)

    from app.config import settings

    schema, warehouse_id = args.schema, args.warehouse_id or settings.warehouse_id
    if not schema or not warehouse_id:
        import bundle_info  # sits next to this script

        info = bundle_info.summary()
        schema = schema or bundle_info.schema_full_name(info)
        warehouse_id = warehouse_id or bundle_info.warehouse_id(info)

    run, close = _warehouse_runner(warehouse_id)
    try:
        me = me_from_settings()  # same identity `make seed` / `make extracts` used
        data = generate(me)
        report = verify(
            run, check_schema_name(schema), data, expected_stats(data), redact=me or ()
        )
    finally:
        close()
    print(f"Checking {schema}")
    print("\n".join(report.lines))
    if report.problems:
        print("\nFAILED: silver does not match the canonical dataset:")
        print("\n".join(f"  - {p}" for p in report.problems))
        return 1
    print("\nOK: silver equals the canonical dataset; rejects and gold totals match.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

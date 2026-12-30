"""Unit tests for scripts/verify_silver.py's compare logic, using a fake warehouse (no network)."""

import importlib.util
from datetime import UTC, date
from pathlib import Path

import pytest

from app.extracts import expected_stats, natural_keys
from app.generate import generate

SPEC = importlib.util.spec_from_file_location(
    "verify_silver", Path(__file__).resolve().parents[2] / "scripts" / "verify_silver.py"
)
verify_silver = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(verify_silver)

SCHEMA = "workspace.dev_someone_matchmaker"


class FakeWarehouse:
    """Answers each verify query from the canonical data; tests then tamper with `rows`.

    Like the real warehouse it receives the schema as a bound parameter, never inside the SQL.
    """

    def __init__(self) -> None:
        keys = natural_keys(generate())
        self.rows: dict[str, list[tuple]] = {
            name: list(counter.elements()) for name, counter in keys.items()
        }
        stats = expected_stats()
        self.rows["rejects"] = list(stats.rejects)
        self.rows["bronze_survey_rows"] = [
            (len(self.rows["consultant_skill"]) + stats.stale_survey_rows,)
        ]
        self.rows["silver_consultant_skill_rows"] = [(len(self.rows["consultant_skill"]),)]
        self.rows["gold_skill_coverage_rows"] = [(80,)]
        self.rows["gold_skill_demand_supply_requests"] = [(120,)]
        self.rows["gold_collab_flow_requests"] = [(120,)]
        self._by_sql = {sql: name for name, sql in verify_silver.QUERIES.items()}
        self.calls: list[tuple[str, dict]] = []

    def __call__(self, sql: str, params: dict) -> list[tuple]:
        self.calls.append((sql, params))
        return self.rows[self._by_sql[sql]]


def run(warehouse: FakeWarehouse):
    return verify_silver.verify(warehouse, SCHEMA, generate(), expected_stats())


def test_silver_equal_to_canonical_reports_no_problems_and_prints_counts():
    report = run(FakeWarehouse())
    assert report.problems == []
    text = "\n".join(report.lines)
    assert "consultant: 60" in text
    assert "request: 120" in text
    assert "silver_rejects: 8" in text


ME = ("Test Person", "test.person@example.com")


def test_silver_built_with_me_verifies_against_canonical_data_with_me():
    data = generate(me=ME)
    keys = natural_keys(data)
    warehouse = FakeWarehouse()
    warehouse.rows.update({t: list(keys[t].elements()) for t in keys})
    report = verify_silver.verify(warehouse, SCHEMA, data, expected_stats(data))
    assert report.problems == []


def test_silver_without_me_fails_against_canonical_data_with_me():
    # the pipeline processed extracts made WITHOUT the identity; verifying WITH it must notice
    data = generate(me=ME)
    report = verify_silver.verify(FakeWarehouse(), SCHEMA, data, expected_stats(data))
    assert any("consultant:" in p and ME[1] in p for p in report.problems)


def test_the_schema_is_bound_as_a_parameter_never_interpolated_into_sql():
    wh = FakeWarehouse()
    run(wh)
    assert wh.calls
    for sql, params in wh.calls:
        assert params == {"schema": SCHEMA}
        assert SCHEMA not in sql and "IDENTIFIER(:schema" in sql


def test_a_missing_and_a_changed_row_are_named_in_the_problems():
    wh = FakeWarehouse()
    email, skill, proficiency, years = wh.rows["consultant_skill"][0]
    wh.rows["consultant_skill"][0] = (email, skill, proficiency % 5 + 1, years)  # wrong winner
    dropped = wh.rows["consultant"].pop()
    report = run(wh)
    joined = "\n".join(report.problems)
    assert "consultant_skill" in joined and email in joined
    assert "consultant" in joined and dropped[0] in joined
    assert report.problems


def test_an_extra_duplicate_row_in_silver_is_a_problem():
    wh = FakeWarehouse()
    wh.rows["request"].append(wh.rows["request"][0])
    assert any("request" in p for p in run(wh).problems)


def test_an_orphaned_consultant_skill_row_fails_even_though_the_join_finds_no_parent():
    wh = FakeWarehouse()
    # what a LEFT JOIN returns for a silver row whose consultant is missing from silver_consultant
    wh.rows["consultant_skill"].append((None, "Python", 3, 2))
    assert any("consultant_skill" in p and "unexpected" in p for p in run(wh).problems)


def test_an_orphaned_assignment_row_fails():
    wh = FakeWarehouse()
    wh.rows["assignment"].append((None, None, "Developer", date(2026, 1, 1), date(2026, 2, 1), 50))
    assert any("assignment" in p and "unexpected" in p for p in run(wh).problems)


def test_an_extra_but_otherwise_valid_row_fails():
    wh = FakeWarehouse()
    wh.rows["client"].append(("Made Up Client",))
    wh.rows["consultant_skill"].append(("alex.reed@example.com", "Python", 5, 1))
    problems = "\n".join(run(wh).problems)
    assert "client" in problems and "Made Up Client" in problems
    assert "consultant_skill" in problems


def test_timezone_aware_timestamps_from_the_warehouse_compare_equal():
    wh = FakeWarehouse()
    wh.rows["request"] = [
        tuple(v.replace(tzinfo=UTC) if hasattr(v, "tzinfo") and v.tzinfo is None else v for v in r)
        for r in wh.rows["request"]
    ]
    assert run(wh).problems == []


def test_swapping_reasons_between_rejects_fails_even_when_totals_match():
    wh = FakeWarehouse()
    (id_a, reason_a), (id_b, reason_b) = wh.rows["rejects"][0], wh.rows["rejects"][-1]
    assert reason_a != reason_b
    wh.rows["rejects"][0], wh.rows["rejects"][-1] = (id_a, reason_b), (id_b, reason_a)
    problems = "\n".join(run(wh).problems)
    assert "silver_rejects" in problems and id_a in problems


def test_a_wrong_request_id_in_rejects_fails_even_when_reasons_match():
    wh = FakeWarehouse()
    wh.rows["rejects"][0] = ("R9999", wh.rows["rejects"][0][1])
    assert any("silver_rejects" in p and "R9999" in p for p in run(wh).problems)


def test_the_observed_stale_row_count_is_printed_and_must_match_the_expected():
    wh = FakeWarehouse()
    stale = expected_stats().stale_survey_rows
    assert f"observed stale survey rows dropped: {stale} (expected {stale})" in "\n".join(
        run(wh).lines
    )
    wh.rows["bronze_survey_rows"] = [(wh.rows["bronze_survey_rows"][0][0] - 1,)]
    assert any("stale" in p and str(stale - 1) in p for p in run(wh).problems)


def test_wrong_reject_count_is_a_problem():
    wh = FakeWarehouse()
    wh.rows["rejects"].pop()
    assert any("silver_rejects" in p and "7" in p for p in run(wh).problems)


@pytest.mark.parametrize("reason", [None, ""])
def test_every_reject_must_have_a_reason(reason):
    wh = FakeWarehouse()
    wh.rows["rejects"][0] = (wh.rows["rejects"][0][0], reason)
    assert any("reason" in p for p in run(wh).problems)


def test_reject_reasons_must_match_the_generator():
    wh = FakeWarehouse()
    wh.rows["rejects"][0] = (wh.rows["rejects"][0][0], "unknown_skill")
    assert any("reason" in p for p in run(wh).problems)


def test_empty_gold_tables_or_wrong_totals_are_problems():
    wh = FakeWarehouse()
    wh.rows["gold_skill_coverage_rows"] = [(0,)]
    wh.rows["gold_collab_flow_requests"] = [(119,)]
    problems = "\n".join(run(wh).problems)
    assert "gold_skill_coverage" in problems
    assert "gold_collab_flow" in problems


@pytest.mark.parametrize("bad", ["workspace", "a.b.c", "workspace.x; DROP TABLE y", "a b.c", ""])
def test_schema_name_is_validated_before_it_goes_into_sql(bad):
    with pytest.raises(ValueError):
        verify_silver.check_schema_name(bad)


def test_schema_name_accepts_catalog_dot_schema():
    assert verify_silver.check_schema_name(SCHEMA) == SCHEMA


def test_a_mismatch_involving_the_seed_identity_is_redacted_in_the_printed_problems():
    data = generate(me=ME)
    # silver built WITHOUT the identity: the diff would print the name and email
    unredacted = verify_silver.verify(FakeWarehouse(), SCHEMA, data, expected_stats(data))
    assert any(ME[1] in p for p in unredacted.problems)  # proves the leak is real without redaction

    report = verify_silver.verify(
        FakeWarehouse(), SCHEMA, data, expected_stats(data), redact=ME
    )
    text = "\n".join(report.problems + report.lines)
    assert ME[0] not in text and ME[1] not in text and ME[1].upper() not in text
    assert "<seed-identity>" in text
    assert any(p.startswith("consultant:") for p in report.problems)  # still says where

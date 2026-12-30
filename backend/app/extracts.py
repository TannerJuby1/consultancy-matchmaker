"""Render the canonical dataset as four messy departmental extracts (Tier 2 input).

Each department exports the same truth in its own sloppy way, and the pipeline's silver layer
must undo exactly that sloppiness:

- HR roster (CSV): ids like ' c007 ', mixed-case emails with trailing spaces.
- Project / PSA (JSON lines): project and assignment records in one file, messy ids.
- Skills survey (CSV): ratings 1-10, skill-name variants ('delta lake', 'Delta-Lake',
  'DELTA_LAKE'), and older duplicate rows per consultant and skill (the latest date wins).
- Request log (CSV): two timestamp formats, plus a few rows naming people HR has never heard of.

The mess is lossless: every canonical value can be recovered, so a test can prove that silver
equals the canonical dataset. Everything is deterministic (own fixed seed, no clock).
"""

import csv
import json
import random
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

from app.generate import SKILLS, TODAY, generate, me_from_settings

EXTRACT_SEED = 20261231
REJECT_ROWS = 8  # extra request-log rows that must end up in silver_rejects, never in silver
SURVEY_LATEST = date(2026, 11, 1)  # the latest survey row of each pair falls 0-29 days after this

HR_COLUMNS = [
    "emp_id", "full_name", "work_email", "office", "timezone", "work_start_hour", "work_end_hour",
]  # fmt: skip
SURVEY_COLUMNS = ["emp_id", "skill", "rating", "years_experience", "survey_date"]
REQUEST_COLUMNS = [
    "request_id", "requester_id", "expert_id", "skill", "kind", "status", "created_at",
    "responded_at",
]  # fmt: skip


@dataclass(frozen=True)
class ExtractStats:
    """What the pipeline should report after it reads the extracts."""

    reject_count: int  # request-log rows that must land in silver_rejects
    reject_reasons: dict[str, int]  # reason -> rows
    rejects: tuple[tuple[str, str], ...]  # (request_id, reason) of every planted reject
    stale_survey_rows: int  # older duplicate survey rows that silver must drop


def _emp(consultant_id: int) -> str:
    return f"C{consultant_id:03d}"


def _messy_id(rng: random.Random, clean: str) -> str:
    return rng.choice([clean, clean.lower(), f" {clean} ", f"{clean} ", f" {clean.lower()}"])


def _messy_skill(rng: random.Random, name: str) -> str:
    return rng.choice(
        [
            name,
            name.lower(),
            name.upper().replace(" ", "_"),
            name.replace(" ", "-"),
            f" {name}  ",
            name.replace(" ", "  "),
        ]
    )


def _messy_email(rng: random.Random, email: str) -> str:
    return rng.choice([email, email.title(), email.upper(), f"{email} ", f" {email.title()} "])


def _timestamp(rng: random.Random, value: datetime | None) -> str:
    if value is None:
        return ""
    if rng.random() < 0.5:
        return value.strftime("%Y-%m-%dT%H:%M:%SZ")
    return value.strftime("%m/%d/%Y %H:%M")


def _rating(rng: random.Random, proficiency: int) -> int:
    return 2 * proficiency - rng.choice([0, 1])  # ceil(rating / 2) gives proficiency back


def _build(data: dict[str, list[dict]]) -> tuple[dict[str, list], ExtractStats]:
    rng = random.Random(EXTRACT_SEED)
    consultants = {c["id"]: c for c in data["consultant"]}
    skills = {s["id"]: s["name"] for s in data["skill"]}
    clients = {c["id"]: c["name"] for c in data["client"]}
    hr = [
        [
            _messy_id(rng, _emp(c["id"])),
            c["name"],
            _messy_email(rng, c["email"]),
            c["office"],
            c["timezone"],
            c["work_start_hour"],
            c["work_end_hour"],
        ]
        for c in data["consultant"]
    ]

    psa: list[dict] = [
        {
            "record": "project",
            "project_id": _messy_id(rng, f"P{p['id']:03d}"),
            "project_name": p["name"],
            "client_name": clients[p["client_id"]],
        }
        for p in data["project"]
    ]
    psa += [
        {
            "record": "assignment",
            "emp_id": _messy_id(rng, _emp(a["consultant_id"])),
            "project_id": _messy_id(rng, f"P{a['project_id']:03d}"),
            "role": a["role"],
            "start_date": a["start_date"].isoformat(),
            "end_date": a["end_date"].isoformat(),
            "allocation_pct": a["allocation_pct"],
        }
        for a in data["assignment"]
    ]

    survey: list[list] = []
    stale_rows = 0
    for cs in data["consultant_skill"]:
        emp, skill = _emp(cs["consultant_id"]), skills[cs["skill_id"]]
        latest = SURVEY_LATEST + timedelta(days=rng.randint(0, 29))
        survey.append(
            [
                _messy_id(rng, emp),
                _messy_skill(rng, skill),
                _rating(rng, cs["proficiency"]),
                cs["years_experience"],
                latest.isoformat(),
            ]
        )
        for days_older in sorted(rng.sample(range(20, 400), rng.randint(1, 2))):
            other = rng.choice([p for p in range(1, 6) if p != cs["proficiency"]])
            survey.append(
                [
                    _messy_id(rng, emp),
                    _messy_skill(rng, skill),
                    _rating(rng, other),
                    max(0, cs["years_experience"] - rng.randint(1, 3)),
                    (latest - timedelta(days=days_older)).isoformat(),
                ]
            )
            stale_rows += 1
    rng.shuffle(survey)  # file order must not reveal which row is the latest

    requests = [
        [
            f"R{r['id']:04d}",
            _messy_id(rng, _emp(r["requester_id"])),
            _messy_id(rng, _emp(r["expert_id"])),
            _messy_skill(rng, skills[r["skill_id"]]),
            r["kind"],
            r["status"],
            _timestamp(rng, r["created_at"]),
            _timestamp(rng, r["responded_at"]),
        ]
        for r in data["request"]
    ]

    # Rejectable rows: half name a requester HR does not know, half an unknown expert.
    anchor = datetime(TODAY.year, TODAY.month, TODAY.day, tzinfo=UTC)
    reasons = {"unknown_requester": 0, "unknown_expert": 0}
    rejects: list[tuple[str, str]] = []
    for i in range(REJECT_ROWS):
        unknown_requester = i < REJECT_ROWS // 2
        known = _emp(rng.choice(list(consultants)))
        ghost = f"C{900 + i}"
        requester, expert = (ghost, known) if unknown_requester else (known, ghost)
        reason = "unknown_requester" if unknown_requester else "unknown_expert"
        reasons[reason] += 1
        created = anchor - timedelta(minutes=rng.randint(0, 365 * 24 * 60))
        request_id = f"R{len(data['request']) + i + 1:04d}"
        rejects.append((request_id, reason))
        requests.append(
            [
                request_id,
                _messy_id(rng, requester),
                _messy_id(rng, expert),
                _messy_skill(rng, rng.choice(SKILLS)),
                rng.choice(["session", "review"]),
                "open",
                _timestamp(rng, created),
                "",
            ]
        )
    rng.shuffle(requests)

    stats = ExtractStats(
        reject_count=REJECT_ROWS,
        reject_reasons=reasons,
        rejects=tuple(rejects),
        stale_survey_rows=stale_rows,
    )
    return {"hr": hr, "psa": psa, "survey": survey, "requests": requests}, stats


def expected_stats(data: dict[str, list[dict]] | None = None) -> ExtractStats:
    """Pure: the reject and stale-duplicate counts the pipeline should find in the extracts."""
    return _build(data if data is not None else generate())[1]


def render(out_dir: Path | str, data: dict[str, list[dict]] | None = None) -> ExtractStats:
    """Write hr/, psa/, survey/ and requests/ files under `out_dir`; return the expected stats."""
    data = data if data is not None else generate()
    files, stats = _build(data)
    out = Path(out_dir)

    def write_csv(rel: str, header: list[str], rows: list[list]) -> None:
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f, lineterminator="\n")
            writer.writerow(header)
            writer.writerows(rows)

    write_csv("hr/hr_roster.csv", HR_COLUMNS, files["hr"])
    write_csv("survey/skills_survey.csv", SURVEY_COLUMNS, files["survey"])
    write_csv("requests/request_log.csv", REQUEST_COLUMNS, files["requests"])
    psa_path = out / "psa" / "psa_projects.jsonl"
    psa_path.parent.mkdir(parents=True, exist_ok=True)
    psa_path.write_text(
        "".join(json.dumps(rec, sort_keys=True) + "\n" for rec in files["psa"]), encoding="utf-8"
    )
    return stats


def natural_keys(data: dict[str, list[dict]]) -> dict[str, Counter[tuple]]:
    """The canonical dataset as multisets of natural-key tuples, one per silver table.

    Both the reference normalizer (tests) and `scripts/verify_silver.py` (warehouse rows) produce
    this same shape, so "silver equals canonical" is one dictionary comparison. Timestamps are
    naive UTC; surrogate ids are left out on purpose (silver does not reproduce them).
    """
    consultants = {c["id"]: c for c in data["consultant"]}
    skills = {s["id"]: s["name"] for s in data["skill"]}
    clients = {c["id"]: c["name"] for c in data["client"]}
    projects = {p["id"]: p for p in data["project"]}

    def naive(value: datetime | None) -> datetime | None:
        return value.astimezone(UTC).replace(tzinfo=None) if value else None

    def email(consultant_id: int) -> str:
        return consultants[consultant_id]["email"]

    return {
        "consultant": Counter(
            (
                c["email"],
                c["name"],
                c["office"],
                c["timezone"],
                c["work_start_hour"],
                c["work_end_hour"],
            )  # fmt: skip
            for c in data["consultant"]
        ),
        "skill": Counter((s["name"],) for s in data["skill"]),
        "consultant_skill": Counter(
            (
                email(r["consultant_id"]),
                skills[r["skill_id"]],
                r["proficiency"],
                r["years_experience"],
            )  # fmt: skip
            for r in data["consultant_skill"]
        ),
        "client": Counter((c["name"],) for c in data["client"]),
        "project": Counter((p["name"], clients[p["client_id"]]) for p in data["project"]),
        "assignment": Counter(
            (
                email(a["consultant_id"]),
                projects[a["project_id"]]["name"],
                a["role"],
                a["start_date"],
                a["end_date"],
                a["allocation_pct"],
            )  # fmt: skip
            for a in data["assignment"]
        ),
        "request": Counter(
            (
                email(r["requester_id"]),
                email(r["expert_id"]),
                skills[r["skill_id"]],
                r["kind"],
                naive(r["created_at"]),
                r["status"],
                naive(r["responded_at"]),
            )  # fmt: skip
            for r in data["request"]
        ),
    }


def require_ignored_dir(target: Path) -> None:
    """Exit unless git ignores `target`: personalized extracts must never be commit-able."""
    import subprocess

    resolved = target.resolve()
    probe = subprocess.run(
        ["git", "check-ignore", "-q", str(resolved)],
        cwd=Path(__file__).parent,
        capture_output=True,
        check=False,
    )
    if probe.returncode != 0:
        raise SystemExit(
            f"Refusing to write personalized extracts to {resolved}: it is not a git-ignored "
            "directory. Use the default (build/extracts) or add the directory to .gitignore."
        )


if __name__ == "__main__":  # `make extracts`: python -m app.extracts [out_dir]
    import sys

    target = Path(sys.argv[1] if len(sys.argv) > 1 else "../build/extracts")
    me = me_from_settings()  # same identity as `make seed`
    if me is not None:
        require_ignored_dir(target)
    result = render(target, generate(me))
    print(f"Wrote extracts to {target.resolve()}")
    print(f"Expected silver_rejects rows: {result.reject_count} {result.reject_reasons}")
    print(f"Stale survey duplicates that silver must drop: {result.stale_survey_rows}")

"""Canonical, deterministic dataset (fictional people; stdlib only).

`generate()` returns rows per table name as plain dicts with explicit integer ids. The same
seed always gives the same data, so Lakebase, the tests and (later) the messy departmental
extracts can all be checked against one source of truth.
"""

import random
from datetime import UTC, date, datetime, timedelta

from app.identity import MAX_NAME_LEN, is_valid_email

SEED = 20261231
TODAY = date(2026, 12, 1)  # fixed "now" so output never depends on the real date

N_CONSULTANTS = 60
N_CLIENTS = 15
N_PROJECTS = 40
N_REQUESTS = 120

US_FIRST = ["Alex", "Jordan", "Taylor", "Morgan", "Casey", "Riley", "Avery", "Quinn", "Parker",
            "Hayden", "Rowan", "Skyler", "Dana", "Jamie", "Logan"]  # fmt: skip
US_LAST = ["Walker", "Hughes", "Foster", "Bennett", "Reed", "Brooks", "Coleman", "Murphy",
           "Sullivan", "Powell", "Barnes", "Fisher", "Gibson", "Hayes", "Ellis"]  # fmt: skip
IN_FIRST = ["Aarav", "Vivaan", "Anaya", "Diya", "Ishaan", "Kavya", "Rohan", "Meera", "Arjun",
            "Nisha", "Karan", "Priya", "Rahul", "Sneha", "Vikram"]  # fmt: skip
IN_LAST = ["Sharma", "Iyer", "Nair", "Reddy", "Patel", "Menon", "Gupta", "Rao", "Kulkarni",
           "Joshi", "Bhat", "Chatterjee", "Desai", "Kapoor", "Mehta"]  # fmt: skip
US_ZONES = ["America/New_York", "America/Chicago", "America/Denver", "America/Los_Angeles"]

SKILLS = ["Python", "SQL", "Spark", "Databricks", "Delta Lake", "Data Modeling", "dbt", "Airflow",
          "Kafka", "MLflow", "Machine Learning", "Terraform", "AWS", "Azure", "React",
          "TypeScript", "FastAPI", "Power BI", "Data Governance", "Prompt Engineering"]  # fmt: skip

CLIENT_NAMES = ["Northwind Retail", "Contoso Energy", "Fabrikam Health", "Tailspin Air",
                "Wingtip Logistics", "Litware Bank", "Adventure Foods", "Proseware Media",
                "Lucerne Insurance", "Blue Yonder Telecom", "Coho Pharma", "Margie Travel",
                "Alpine Motors", "Relecloud Games", "Trey Research"]  # fmt: skip
PROJECT_THEMES = ["Lakehouse Migration", "Churn Model", "Streaming Ingest", "Cost Optimization",
                  "Data Governance Rollout", "Forecasting Platform", "BI Modernization",
                  "Customer 360", "Fraud Detection", "GenAI Assistant"]  # fmt: skip
ROLES = ["Data Engineer", "Solutions Architect", "ML Engineer", "Analytics Engineer",
         "Tech Lead", "Developer"]  # fmt: skip

STATUS_WEIGHTS = {"open": 25, "accepted": 25, "completed": 40, "declined": 10}


# The consultant `generate(me=...)` renames (US; 7 skills, 2 assignments, 3 sent + 3 received).
ME_ID = 60


def me_from_settings() -> tuple[str, str] | None:
    """The developer's (name, email) from SEED_ME_NAME / SEED_ME_EMAIL, or None unless both are set.

    The one place `make seed`, `make extracts` and `verify_silver.py` read it, so Lakebase and the
    pipeline always describe the same person.
    """
    from app.config import settings  # lazy: the generator itself stays free of settings

    name, email = settings.seed_me_name.strip(), settings.seed_me_email.strip()
    if not (name and email):
        return None
    _check_me(name, email)
    return name, email.lower()


def _check_me(name: str, email: str) -> None:
    """Reject a bad seed identity. The messages never contain the values (they are personal)."""
    if not is_valid_email(email):
        raise ValueError("SEED_ME_EMAIL is not a valid email address (expected name@host.tld)")
    if not 1 <= len(name) <= MAX_NAME_LEN:
        raise ValueError(f"SEED_ME_NAME must be 1 to {MAX_NAME_LEN} characters")


def generate(me: tuple[str, str] | None = None) -> dict[str, list[dict]]:
    """The canonical dataset. `me` = (name, email) replaces only those two fields of consultant
    ME_ID, so every row count and relationship is identical with or without it."""
    rng = random.Random(SEED)

    clients = [{"id": i, "name": name} for i, name in enumerate(CLIENT_NAMES[:N_CLIENTS], start=1)]
    skills = [{"id": i, "name": name} for i, name in enumerate(SKILLS, start=1)]

    consultants = []
    pools = {
        "US": rng.sample([(f, last) for f in US_FIRST for last in US_LAST], N_CONSULTANTS),
        "India": rng.sample([(f, last) for f in IN_FIRST for last in IN_LAST], N_CONSULTANTS),
    }
    for i in range(1, N_CONSULTANTS + 1):
        office = "US" if i % 5 < 3 else "India"  # 36 US, 24 India
        first, last = pools[office].pop()
        start = rng.choice([8, 9]) if office == "US" else rng.choice([9, 10])
        consultants.append(
            {
                "id": i,
                "name": f"{first} {last}",
                "email": f"{first}.{last}@example.com".lower(),
                "office": office,
                "timezone": rng.choice(US_ZONES) if office == "US" else "Asia/Kolkata",
                "work_start_hour": start,
                "work_end_hour": start + 8,
            }
        )

    if me is not None:  # after all random draws, so nothing else can shift
        _check_me(*me)
        consultants[ME_ID - 1].update(name=me[0], email=me[1].lower())

    consultant_skills = []
    skills_of: dict[int, list[int]] = {}
    for c in consultants:
        chosen = rng.sample([s["id"] for s in skills], rng.randint(3, 8))
        skills_of[c["id"]] = chosen
        for skill_id in chosen:
            proficiency = rng.randint(1, 5)
            years = min(15, round(proficiency * rng.uniform(0.0, 3.2)))
            consultant_skills.append(
                {
                    "id": len(consultant_skills) + 1,
                    "consultant_id": c["id"],
                    "skill_id": skill_id,
                    "proficiency": proficiency,
                    "years_experience": years,
                }
            )

    projects = [
        {
            "id": i,
            "client_id": rng.choice(clients)["id"],
            "name": f"{rng.choice(PROJECT_THEMES)} {i}",
        }
        for i in range(1, N_PROJECTS + 1)
    ]

    assignments = []
    for c in consultants:
        for _ in range(rng.randint(0, 2)):
            start = TODAY - timedelta(days=rng.randint(30, 540))
            end = start + timedelta(days=rng.randint(60, 400))
            assignments.append(
                {
                    "id": len(assignments) + 1,
                    "consultant_id": c["id"],
                    "project_id": rng.choice(projects)["id"],
                    "role": rng.choice(ROLES),
                    "start_date": start,
                    "end_date": end,
                    "allocation_pct": rng.choice([25, 50, 75, 100]),
                }
            )

    statuses = list(STATUS_WEIGHTS)
    weights = list(STATUS_WEIGHTS.values())
    anchor = datetime(TODAY.year, TODAY.month, TODAY.day, tzinfo=UTC)
    requests = []
    for i in range(1, N_REQUESTS + 1):
        requester, expert = rng.sample(consultants, 2)
        status = rng.choices(statuses, weights)[0]
        created = anchor - timedelta(minutes=rng.randint(0, 365 * 24 * 60))
        responded = None
        if status != "open":
            responded = created + timedelta(minutes=rng.randint(30, 96 * 60))
        requests.append(
            {
                "id": i,
                "requester_id": requester["id"],
                "expert_id": expert["id"],
                "skill_id": rng.choice(skills_of[expert["id"]]),  # asks for what the expert has
                "kind": rng.choice(["session", "review"]),
                "status": status,
                "created_at": created,
                "responded_at": responded,
            }
        )

    return {
        "client": clients,
        "skill": skills,
        "consultant": consultants,
        "project": projects,
        "consultant_skill": consultant_skills,
        "assignment": assignments,
        "request": requests,
    }

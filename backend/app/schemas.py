"""Response models (the API contract). Routes never return ORM objects, only these.

Every list endpoint returns `{items, total, limit, offset}` so the UI pages the same way
everywhere. Datetimes are always timezone-aware UTC (SQLite, used in tests, drops the zone).
"""

from datetime import UTC, date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

# Mirrors models.OFFICES / REQUEST_KINDS / REQUEST_STATUSES; Literal types make the generated
# TypeScript a union instead of `string`. Query values outside these are rejected with 422.
Office = Literal["US", "India"]
RequestKind = Literal["session", "review"]
RequestStatus = Literal["open", "accepted", "completed", "declined"]


def _as_utc(value: datetime) -> datetime:
    return value if value.tzinfo else value.replace(tzinfo=UTC)


UtcDatetime = Annotated[datetime, AfterValidator(_as_utc)]


class Health(BaseModel):
    status: Literal["ok"]


class ErrorRead(BaseModel):
    """Body of an expected error, e.g. 404 `{"detail": "Consultant not found"}`."""

    detail: str


class UserRead(BaseModel):
    email: str | None
    name: str
    is_dev: bool  # True only for the local fallback user


class ClientRef(BaseModel):
    id: int
    name: str


class ProjectRef(BaseModel):
    id: int
    name: str


class SkillRef(BaseModel):
    id: int
    name: str


class ConsultantRef(BaseModel):
    id: int
    name: str


class SkillRead(BaseModel):
    id: int
    name: str
    consultant_count: int


class SkillPage(BaseModel):
    items: list[SkillRead]
    total: int
    limit: int
    offset: int


class ConsultantSkillRead(BaseModel):
    skill_id: int
    name: str
    proficiency: int
    years_experience: int


class RequestRead(BaseModel):
    id: int
    kind: RequestKind
    status: RequestStatus
    created_at: UtcDatetime
    responded_at: UtcDatetime | None
    skill: SkillRef
    requester: ConsultantRef
    expert: ConsultantRef


class RequestPage(BaseModel):
    items: list[RequestRead]
    total: int
    limit: int
    offset: int


class AssignmentRead(BaseModel):
    """One of a consultant's assignments (names the project and its client)."""

    id: int
    role: str
    start_date: date
    end_date: date
    allocation_pct: int
    project: ProjectRef
    client: ClientRef


class ConsultantRead(BaseModel):
    id: int
    name: str
    email: str
    office: Office
    timezone: str
    work_start_hour: int
    work_end_hour: int
    available: bool  # no assignment covering today at >= 100% allocation
    skills: list[ConsultantSkillRead]


class ConsultantDetailRead(ConsultantRead):
    assignments: list[AssignmentRead]
    requests_made: list[RequestRead]
    requests_received: list[RequestRead]


class AllocationMonthRead(BaseModel):
    """Summed allocation_pct of the assignments that overlap any day of one month."""

    month: Annotated[str, Field(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")]  # YYYY-MM
    allocation_pct: Annotated[int, Field(ge=0)]  # may exceed 100 (overbooked); never capped


class AllocationRead(BaseModel):
    as_of: date  # "today" for every number below (the server's date; the UI uses it too)
    current_allocation_pct: Annotated[int, Field(ge=0)]  # assignments covering today
    capacity_pct: Annotated[int, Field(ge=0, le=100)]  # 100 - current, floored at 0
    timeline: list[AllocationMonthRead]  # 6 months back through 5 ahead of today's month


class MeProfileRead(BaseModel):
    """The signed-in user's own consultant profile plus at-a-glance numbers."""

    consultant: ConsultantDetailRead
    sent_pending: Annotated[int, Field(ge=0)]  # open requests I sent
    received_pending: Annotated[int, Field(ge=0)]  # open requests waiting for me
    allocation: AllocationRead


class ConsultantPage(BaseModel):
    items: list[ConsultantRead]
    total: int
    limit: int
    offset: int


class ProjectRead(BaseModel):
    id: int
    name: str
    client: ClientRef
    team_size: int


class ProjectAssignmentRead(BaseModel):
    """One team member on a project."""

    id: int
    role: str
    start_date: date
    end_date: date
    allocation_pct: int
    consultant: ConsultantRef


class ProjectDetailRead(ProjectRead):
    assignments: list[ProjectAssignmentRead]


class ProjectPage(BaseModel):
    items: list[ProjectRead]
    total: int
    limit: int
    offset: int


class RoadmapItemRead(BaseModel):
    id: str
    title: str
    description: str
    status: Literal["planned"]


class RoadmapRead(BaseModel):
    items: list[RoadmapItemRead]


# --- analytics (gold tables read through the SQL warehouse) ---


# Gold values are validated on the way out too: a warehouse row that breaks these bounds is a
# data problem, reported as 503 rather than served to the charts.
SkillName = Annotated[str, Field(min_length=1, max_length=200)]
Count = Annotated[int, Field(ge=0)]
Proficiency = Annotated[float, Field(ge=0, le=5, allow_inf_nan=False)]


class SkillCoverageRead(BaseModel):
    """Consultants holding a skill in one office (location = office)."""

    skill: SkillName
    office: Office
    consultant_count: Count
    avg_proficiency: Proficiency


class SkillCoverageList(BaseModel):
    items: list[SkillCoverageRead]


class DemandSupplyRead(BaseModel):
    """Requests for a skill (demand) against consultants with proficiency >= 3 (supply)."""

    skill: SkillName
    request_count: Count
    supply_count: Count


class DemandSupplyList(BaseModel):
    items: list[DemandSupplyRead]


class CollabFlowRead(BaseModel):
    """Requests from a requester's office to an expert's office, by status."""

    requester_office: Office
    expert_office: Office
    status: RequestStatus
    request_count: Count


class CollabFlowList(BaseModel):
    items: list[CollabFlowRead]

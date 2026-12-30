from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import ColumnElement, exists, func, or_, select

from app.deps import PathId, Session, Today
from app.filters import ConsultantFilters
from app.models import Assignment, Client, Consultant, ConsultantSkill, Project, Request, Skill
from app.routers.requests import request_select, to_request_read
from app.schemas import (
    AssignmentRead,
    ClientRef,
    ConsultantDetailRead,
    ConsultantPage,
    ConsultantRead,
    ConsultantSkillRead,
    ErrorRead,
    ProjectRef,
)

router = APIRouter(prefix="/consultants", tags=["consultants"])


def _fully_booked(today: date) -> ColumnElement[bool]:
    """Correlated EXISTS: this consultant has an assignment covering `today` at >= 100%."""
    return exists().where(
        Assignment.consultant_id == Consultant.id,
        Assignment.start_date <= today,
        Assignment.end_date >= today,
        Assignment.allocation_pct >= 100,
    )


async def _skills_by_consultant(
    session: Session, consultant_ids: list[int]
) -> dict[int, list[ConsultantSkillRead]]:
    """All skills for a set of consultants in one query."""
    rows = await session.execute(
        select(
            ConsultantSkill.consultant_id,
            ConsultantSkill.skill_id,
            Skill.name,
            ConsultantSkill.proficiency,
            ConsultantSkill.years_experience,
        )
        .join(Skill, Skill.id == ConsultantSkill.skill_id)
        .where(ConsultantSkill.consultant_id.in_(consultant_ids))
        .order_by(Skill.name)
    )
    result: dict[int, list[ConsultantSkillRead]] = {cid: [] for cid in consultant_ids}
    for r in rows:
        result[r.consultant_id].append(
            ConsultantSkillRead(
                skill_id=r.skill_id,
                name=r.name,
                proficiency=r.proficiency,
                years_experience=r.years_experience,
            )
        )
    return result


@router.get(
    "",
    response_model=ConsultantPage,
    status_code=200,
    summary="Find consultants",
    description=(
        "Filters combine with AND. `skill` is a case-insensitive exact skill name; "
        "`min_proficiency` applies to that skill when given, otherwise to any of the "
        "consultant's skills. `location` is the office. `available=true` means no assignment "
        "covers today with allocation >= 100%. `q` is a case-insensitive substring of the "
        "consultant's name or of one of their skill names."
    ),
)
async def list_consultants(
    session: Session,
    today: Today,
    f: Annotated[ConsultantFilters, Query()],
) -> ConsultantPage:
    conditions: list[ColumnElement[bool]] = []
    if f.skill is not None or f.min_proficiency is not None:
        match = [ConsultantSkill.consultant_id == Consultant.id]
        if f.skill is not None:
            match.append(
                ConsultantSkill.skill_id.in_(
                    select(Skill.id).where(func.lower(Skill.name) == f.skill.lower())
                )
            )
        if f.min_proficiency is not None:
            match.append(ConsultantSkill.proficiency >= f.min_proficiency)
        conditions.append(exists().where(*match))
    if f.location is not None:
        conditions.append(Consultant.office == f.location)
    if f.available is not None:
        busy = _fully_booked(today)
        conditions.append(~busy if f.available else busy)
    if f.q is not None:
        by_skill = exists().where(
            ConsultantSkill.consultant_id == Consultant.id,
            ConsultantSkill.skill_id == Skill.id,
            Skill.name.icontains(f.q, autoescape=True),
        )
        conditions.append(or_(Consultant.name.icontains(f.q, autoescape=True), by_skill))

    total = (
        await session.execute(select(func.count()).select_from(Consultant).where(*conditions))
    ).scalar_one()
    rows = (
        await session.execute(
            select(Consultant, _fully_booked(today).label("busy"))
            .where(*conditions)
            .order_by(Consultant.name, Consultant.id)
            .limit(f.limit)
            .offset(f.offset)
        )
    ).all()
    skills = await _skills_by_consultant(session, [c.id for c, _ in rows])
    items = [
        ConsultantRead(
            id=c.id,
            name=c.name,
            email=c.email,
            office=c.office,
            timezone=c.timezone,
            work_start_hour=c.work_start_hour,
            work_end_hour=c.work_end_hour,
            available=not busy,
            skills=skills[c.id],
        )
        for c, busy in rows
    ]
    return ConsultantPage(items=items, total=total, limit=f.limit, offset=f.offset)


async def load_consultant_detail(
    session: Session, today: date, where: ColumnElement[bool]
) -> ConsultantDetailRead | None:
    """One consultant (chosen by `where`) with skills, assignments and both request directions."""
    row = (
        await session.execute(select(Consultant, _fully_booked(today).label("busy")).where(where))
    ).first()
    if row is None:
        return None
    c, busy = row
    skills = (await _skills_by_consultant(session, [c.id]))[c.id]
    assignment_rows = await session.execute(
        select(
            Assignment,
            Project.name.label("project_name"),
            Client.id.label("client_id"),
            Client.name.label("client_name"),
        )
        .join(Project, Project.id == Assignment.project_id)
        .join(Client, Client.id == Project.client_id)
        .where(Assignment.consultant_id == c.id)
        .order_by(Assignment.start_date.desc(), Assignment.id.desc())
    )
    assignments = [
        AssignmentRead(
            id=a.id,
            role=a.role,
            start_date=a.start_date,
            end_date=a.end_date,
            allocation_pct=a.allocation_pct,
            project=ProjectRef(id=a.project_id, name=project_name),
            client=ClientRef(id=client_id, name=client_name),
        )
        for a, project_name, client_id, client_name in assignment_rows
    ]
    request_rows = (
        await session.execute(
            request_select().where(or_(Request.requester_id == c.id, Request.expert_id == c.id))
        )
    ).all()
    made = [to_request_read(r) for r in request_rows if r.requester_id == c.id]
    received = [to_request_read(r) for r in request_rows if r.expert_id == c.id]
    return ConsultantDetailRead(
        id=c.id,
        name=c.name,
        email=c.email,
        office=c.office,
        timezone=c.timezone,
        work_start_hour=c.work_start_hour,
        work_end_hour=c.work_end_hour,
        available=not busy,
        skills=skills,
        assignments=assignments,
        requests_made=made,
        requests_received=received,
    )


@router.get(
    "/{consultant_id}",
    response_model=ConsultantDetailRead,
    status_code=200,
    summary="Get one consultant's profile",
    responses={404: {"model": ErrorRead, "description": "No consultant with that id"}},
)
async def get_consultant(
    consultant_id: PathId, session: Session, today: Today
) -> ConsultantDetailRead:
    detail = await load_consultant_detail(session, today, Consultant.id == consultant_id)
    if detail is None:
        raise HTTPException(status_code=404, detail="Consultant not found")
    return detail

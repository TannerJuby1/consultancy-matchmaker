from typing import Annotated, Any

from fastapi import APIRouter, Query
from sqlalchemy import Row, Select, func, select
from sqlalchemy.orm import aliased

from app.deps import Session
from app.filters import RequestFilters
from app.models import Consultant, Request, Skill
from app.schemas import (
    ConsultantRef,
    RequestPage,
    RequestRead,
    SkillRef,
)

router = APIRouter(prefix="/requests", tags=["requests"])

_Requester = aliased(Consultant)
_Expert = aliased(Consultant)


def request_select() -> Select[Any]:
    """Requests joined to skill, requester and expert in ONE query (no N+1), newest first."""
    return (
        select(
            Request.id,
            Request.kind,
            Request.status,
            Request.created_at,
            Request.responded_at,
            Skill.id.label("skill_id"),
            Skill.name.label("skill_name"),
            _Requester.id.label("requester_id"),
            _Requester.name.label("requester_name"),
            _Expert.id.label("expert_id"),
            _Expert.name.label("expert_name"),
        )
        .join(Skill, Skill.id == Request.skill_id)
        .join(_Requester, _Requester.id == Request.requester_id)
        .join(_Expert, _Expert.id == Request.expert_id)
        .order_by(Request.created_at.desc(), Request.id.desc())
    )


def to_request_read(row: Row[Any]) -> RequestRead:
    return RequestRead(
        id=row.id,
        kind=row.kind,
        status=row.status,
        created_at=row.created_at,
        responded_at=row.responded_at,
        skill=SkillRef(id=row.skill_id, name=row.skill_name),
        requester=ConsultantRef(id=row.requester_id, name=row.requester_name),
        expert=ConsultantRef(id=row.expert_id, name=row.expert_name),
    )


@router.get(
    "",
    response_model=RequestPage,
    status_code=200,
    summary="List expert-help requests",
    description="Newest first. Filter by status and/or kind; both are validated.",
)
async def list_requests(
    session: Session,
    f: Annotated[RequestFilters, Query()],
) -> RequestPage:
    conditions = []
    if f.status is not None:
        conditions.append(Request.status == f.status)
    if f.kind is not None:
        conditions.append(Request.kind == f.kind)
    total = (
        await session.execute(select(func.count()).select_from(Request).where(*conditions))
    ).scalar_one()
    rows = (
        await session.execute(request_select().where(*conditions).limit(f.limit).offset(f.offset))
    ).all()
    return RequestPage(
        items=[to_request_read(r) for r in rows], total=total, limit=f.limit, offset=f.offset
    )

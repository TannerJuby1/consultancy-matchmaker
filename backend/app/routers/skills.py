from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.deps import Session
from app.filters import SkillPageParams
from app.models import ConsultantSkill, Skill
from app.schemas import SkillPage, SkillRead

router = APIRouter(prefix="/skills", tags=["skills"])


@router.get(
    "",
    response_model=SkillPage,
    status_code=200,
    summary="List skills with how many consultants have each",
)
async def list_skills(session: Session, f: Annotated[SkillPageParams, Query()]) -> SkillPage:
    total = (await session.execute(select(func.count()).select_from(Skill))).scalar_one()
    rows = await session.execute(
        select(Skill.id, Skill.name, func.count(ConsultantSkill.id).label("consultant_count"))
        .outerjoin(ConsultantSkill, ConsultantSkill.skill_id == Skill.id)
        .group_by(Skill.id, Skill.name)
        .order_by(Skill.name)
        .limit(f.limit)
        .offset(f.offset)
    )
    items = [SkillRead(id=r.id, name=r.name, consultant_count=r.consultant_count) for r in rows]
    return SkillPage(items=items, total=total, limit=f.limit, offset=f.offset)

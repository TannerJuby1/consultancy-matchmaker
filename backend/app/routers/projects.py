from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import func, select

from app.deps import PathId, Session
from app.filters import PageParams
from app.models import Assignment, Client, Consultant, Project
from app.schemas import (
    ClientRef,
    ConsultantRef,
    ErrorRead,
    ProjectAssignmentRead,
    ProjectDetailRead,
    ProjectPage,
    ProjectRead,
)

router = APIRouter(prefix="/projects", tags=["projects"])


def _project_select():
    """Projects with their client and team size, in one grouped query."""
    return (
        select(
            Project.id,
            Project.name,
            Client.id.label("client_id"),
            Client.name.label("client_name"),
            func.count(func.distinct(Assignment.consultant_id)).label("team_size"),
        )
        .join(Client, Client.id == Project.client_id)
        .outerjoin(Assignment, Assignment.project_id == Project.id)
        .group_by(Project.id, Project.name, Client.id, Client.name)
    )


def _to_read(row) -> ProjectRead:
    return ProjectRead(
        id=row.id,
        name=row.name,
        client=ClientRef(id=row.client_id, name=row.client_name),
        team_size=row.team_size,
    )


@router.get("", response_model=ProjectPage, status_code=200, summary="List projects")
async def list_projects(session: Session, f: Annotated[PageParams, Query()]) -> ProjectPage:
    total = (await session.execute(select(func.count()).select_from(Project))).scalar_one()
    rows = await session.execute(
        _project_select().order_by(Project.name, Project.id).limit(f.limit).offset(f.offset)
    )
    return ProjectPage(
        items=[_to_read(r) for r in rows], total=total, limit=f.limit, offset=f.offset
    )


@router.get(
    "/{project_id}",
    response_model=ProjectDetailRead,
    status_code=200,
    summary="Get one project and its team",
    responses={404: {"model": ErrorRead, "description": "No project with that id"}},
)
async def get_project(project_id: PathId, session: Session) -> ProjectDetailRead:
    row = (await session.execute(_project_select().where(Project.id == project_id))).first()
    if row is None:
        raise HTTPException(status_code=404, detail="Project not found")
    team = await session.execute(
        select(Assignment, Consultant.name)
        .join(Consultant, Consultant.id == Assignment.consultant_id)
        .where(Assignment.project_id == project_id)
        .order_by(Assignment.id)
    )
    assignments = [
        ProjectAssignmentRead(
            id=a.id,
            role=a.role,
            start_date=a.start_date,
            end_date=a.end_date,
            allocation_pct=a.allocation_pct,
            consultant=ConsultantRef(id=a.consultant_id, name=name),
        )
        for a, name in team
    ]
    return ProjectDetailRead(**_to_read(row).model_dump(), assignments=assignments)

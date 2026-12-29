"""Query-parameter models. FastAPI expands each field into its own query parameter, so the
OpenAPI contract (and the generated TypeScript) still lists `skill`, `limit`, ... individually.
"""

from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints

from app.schemas import Office, RequestKind, RequestStatus

MAX_LIMIT = 100
MAX_OFFSET = 1_000_000

# Free-text filters: bounded, and no NUL characters (Postgres text cannot hold them).
TextFilter = Annotated[str, StringConstraints(min_length=1, max_length=100, pattern=r"^[^\x00]+$")]


class PageParams(BaseModel):
    limit: int = Field(default=25, ge=1, le=MAX_LIMIT, description="Page size (1-100)")
    offset: int = Field(default=0, ge=0, le=MAX_OFFSET, description="Rows to skip")


class SkillPageParams(PageParams):
    """Skills are a short reference list, so the UI gets all of them by default."""

    limit: int = Field(default=100, ge=1, le=MAX_LIMIT, description="Page size (1-100)")


class ConsultantFilters(PageParams):
    skill: TextFilter | None = None
    min_proficiency: int | None = Field(default=None, ge=1, le=5)
    location: Office | None = None
    available: bool | None = None
    q: TextFilter | None = None


class RequestFilters(PageParams):
    status: RequestStatus | None = None
    kind: RequestKind | None = None

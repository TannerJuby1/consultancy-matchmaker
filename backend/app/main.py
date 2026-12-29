import logging
from pathlib import Path

import asyncpg
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import InterfaceError, OperationalError

from app.deep_health import router as deep_health_router
from app.routers import consultants, me, projects, requests, roadmap, skills
from app.schemas import ErrorRead, Health

logger = logging.getLogger(__name__)

api = APIRouter(prefix="/api")
api.include_router(deep_health_router)
for module in (me, consultants, skills, projects, requests, roadmap):
    api.include_router(module.router)


@api.get(
    "/health", response_model=Health, status_code=200, summary="Is the API up?", tags=["health"]
)
async def health() -> Health:
    return Health(status="ok")


# Registered LAST: any write to any /api path is 405, whatever (if anything) the static mount
# or a probe-running route would do. GET on an unknown path stays 404.
@api.api_route(
    "/{path:path}",
    methods=["POST", "PUT", "PATCH", "DELETE"],
    status_code=405,
    tags=["read-only"],
    responses={405: {"model": ErrorRead}},
    include_in_schema=False,
)
async def read_only(path: str) -> None:
    raise HTTPException(status_code=405, detail="Method Not Allowed", headers={"Allow": "GET"})


app = FastAPI(
    title="Koantek Skill & Knowledge Matchmaker",
    responses={503: {"model": ErrorRead, "description": "Database unavailable"}},
)

# Failures that mean "the database cannot be reached" (after db.py's own connect retries),
# including SQLAlchemy's wrappers. One handler, so no route needs its own try/except.
DB_UNAVAILABLE = (
    asyncpg.CannotConnectNowError,  # database still waking up
    asyncpg.PostgresConnectionError,
    asyncpg.InterfaceError,
    OperationalError,
    InterfaceError,
    OSError,
    TimeoutError,
)


async def database_unavailable(_request: Request, exc: Exception) -> JSONResponse:
    # Log only the class name: driver messages can carry hosts, usernames or tokens.
    logger.warning("database unavailable: %s", type(exc).__name__)
    return JSONResponse({"detail": "Database unavailable"}, status_code=503)


for _exc in DB_UNAVAILABLE:
    app.add_exception_handler(_exc, database_unavailable)
app.include_router(api)

# The built React app is copied to backend/static at build time (see databricks.yml).
_static = Path(__file__).resolve().parent.parent / "static"
if _static.is_dir():
    app.mount("/", StaticFiles(directory=_static, html=True), name="frontend")

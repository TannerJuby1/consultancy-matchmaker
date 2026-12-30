import logging
from pathlib import Path

import asyncpg
from fastapi import APIRouter, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import InterfaceError, OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.responses import Response
from starlette.types import Scope

from app.deep_health import router as deep_health_router
from app.routers import analytics, consultants, me, me_profile, projects, requests, roadmap, skills
from app.schemas import ErrorRead, Health
from app.warehouse import WarehouseUnavailable

logger = logging.getLogger(__name__)

api = APIRouter(prefix="/api")
api.include_router(deep_health_router)
for module in (me, me_profile, consultants, skills, projects, requests, roadmap, analytics):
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


async def warehouse_unavailable(_request: Request, exc: Exception) -> JSONResponse:
    # The layer already logged the class name; the body never carries driver text.
    return JSONResponse({"detail": "Warehouse unavailable"}, status_code=503)


class SpaStaticFiles(StaticFiles):
    """Static files plus the single-page-app fallback.

    React Router owns URLs like /projects or /consultants/5, which are not files. On a deep link
    or reload those would 404, so an unknown extension-less non-API path serves index.html.
    """

    async def get_response(self, path: str, scope: Scope) -> Response:
        try:
            return await super().get_response(path, scope)
        except StarletteHTTPException as exc:
            is_api = path == "api" or path.startswith("api/")
            if exc.status_code == 404 and not is_api and "." not in path.rsplit("/", 1)[-1]:
                return await super().get_response("index.html", scope)
            raise


def create_app(static_dir: Path | None = None) -> FastAPI:
    """Build the app: API routes first, then (if given) the built SPA as the catch-all mount."""
    created = FastAPI(
        title="Koantek Skill & Knowledge Matchmaker",
        responses={503: {"model": ErrorRead, "description": "Database unavailable"}},
    )
    for exc in DB_UNAVAILABLE:
        created.add_exception_handler(exc, database_unavailable)
    created.add_exception_handler(WarehouseUnavailable, warehouse_unavailable)
    created.include_router(api)
    if static_dir is not None:
        created.mount("/", SpaStaticFiles(directory=static_dir, html=True), name="frontend")
    return created


# The built React app is copied to backend/static at build time (see databricks.yml).
_static = Path(__file__).resolve().parent.parent / "static"
app = create_app(_static if _static.is_dir() else None)

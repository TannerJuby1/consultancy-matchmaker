from pathlib import Path

from fastapi import APIRouter, FastAPI
from fastapi.staticfiles import StaticFiles

from app.deep_health import router as deep_health_router

api = APIRouter(prefix="/api")
api.include_router(deep_health_router)


@api.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


app = FastAPI(title="Koantek Skill & Knowledge Matchmaker")
app.include_router(api)

# The built React app is copied to backend/static at build time (see databricks.yml).
_static = Path(__file__).resolve().parent.parent / "static"
if _static.is_dir():
    app.mount("/", StaticFiles(directory=_static, html=True), name="frontend")

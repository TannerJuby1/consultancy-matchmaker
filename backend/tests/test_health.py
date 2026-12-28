from fastapi.testclient import TestClient

from app.main import app


def test_health_reports_ok():
    assert TestClient(app).get("/api/health").json() == {"status": "ok"}

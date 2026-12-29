from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> TestClient:
    (tmp_path / "index.html").write_text("<html>spa</html>")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets" / "x.js").write_text("console.log(1)")
    # The same factory app.main uses for the real `app`, pointed at a temp static dir.
    return TestClient(create_app(tmp_path))


@pytest.mark.parametrize("path", ["/projects", "/consultants/5", "/requests", "/projects/7"])
def test_deep_links_get_index_html(client: TestClient, path: str) -> None:
    response = client.get(path)
    assert response.status_code == 200
    assert "spa" in response.text


def test_root_and_assets_are_served_normally(client: TestClient) -> None:
    assert "spa" in client.get("/").text
    asset = client.get("/assets/x.js")
    assert asset.status_code == 200
    assert asset.text == "console.log(1)"


def test_missing_asset_is_a_real_404(client: TestClient) -> None:
    assert client.get("/assets/missing.js").status_code == 404


def test_real_api_route_still_answers_with_the_spa_mounted(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_api_get_is_the_json_404(client: TestClient) -> None:
    response = client.get("/api/nope")
    assert response.status_code == 404
    assert response.json() == {"detail": "Not Found"}


def test_api_writes_stay_405(client: TestClient) -> None:
    assert client.post("/api/consultants").status_code == 405


def test_post_to_a_page_path_is_405(client: TestClient) -> None:
    assert client.post("/projects").status_code == 405


def test_without_a_static_dir_pages_are_404_and_api_works() -> None:
    bare = TestClient(create_app(None))
    assert bare.get("/projects").status_code == 404
    assert bare.get("/api/health").json() == {"status": "ok"}

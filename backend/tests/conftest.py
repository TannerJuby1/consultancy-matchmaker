import pytest

from app.config import settings


@pytest.fixture(autouse=True)
def _no_personal_seed_identity(monkeypatch):
    """backend/.env may hold the developer's real SEED_ME_* values; tests must never see them."""
    monkeypatch.setattr(settings, "seed_me_name", "")
    monkeypatch.setattr(settings, "seed_me_email", "")

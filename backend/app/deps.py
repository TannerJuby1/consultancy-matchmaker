"""Shared FastAPI dependencies: database session, caller identity, "today", paging params."""

from collections.abc import AsyncIterator
from datetime import date
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Path
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import settings
from app.db import get_engine
from app.schemas import UserRead

MAX_ID = 2_147_483_647  # largest 32-bit integer id

PathId = Annotated[int, Path(ge=1, le=MAX_ID)]


@lru_cache
def _sessionmaker() -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(get_engine(), expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with _sessionmaker()() as session:
        yield session


def get_today() -> date:
    """A dependency so tests can pin the date that `available` is judged against."""
    return date.today()


Session = Annotated[AsyncSession, Depends(get_session)]
Today = Annotated[date, Depends(get_today)]


# Access rule: this is a shared directory behind Databricks Apps authentication (the platform
# proxy blocks unauthenticated callers), so every signed-in user may read all consultants,
# projects and requests. Identity is for display (`/me`); no per-user filtering is required.
#
# KNOWN ISSUE / TODO: the forwarded identity headers are trusted from the Databricks Apps proxy
# and are NOT length- or charset-validated here (`/me` only displays them). The profile lookup
# (`/me/profile`) validates its own input: a malformed or overlong email is "no match", never
# queried. TODO: cap length and characters here too (401 on bad values) if the identity is used
# for anything else.
async def current_user(
    x_forwarded_email: Annotated[str | None, Header()] = None,
    x_forwarded_preferred_username: Annotated[str | None, Header()] = None,
) -> UserRead:
    """Who is calling, from the headers the Databricks Apps proxy adds.

    Deliberately does not declare `X-Forwarded-Access-Token`: we never need the user's token,
    so it is never read, logged or returned. The labelled dev user is only for local runs
    (`DATABRICKS_APP_NAME` unset); when deployed a missing identity is a 401, never a dev user.
    """
    email = (x_forwarded_email or "").strip() or None
    username = (x_forwarded_preferred_username or "").strip() or None
    if email is None and username is None:
        if settings.databricks_app_name:  # deployed: the proxy always sets identity
            raise HTTPException(status_code=401, detail="Authentication required")
        # Local dev only: SEED_ME_EMAIL (backend/.env) makes `make dev-api` show your own profile.
        dev_email = settings.seed_me_email.strip() or "dev@localhost"
        return UserRead(email=dev_email, name="Local dev user", is_dev=True)
    return UserRead(email=email, name=username or email or "", is_dev=False)


CurrentUser = Annotated[UserRead, Depends(current_user)]

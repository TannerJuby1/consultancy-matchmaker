from fastapi import APIRouter

from app.deps import CurrentUser
from app.schemas import ErrorRead, UserRead

router = APIRouter(tags=["me"])


@router.get(
    "/me",
    response_model=UserRead,
    status_code=200,
    summary="Who am I?",
    responses={401: {"model": ErrorRead, "description": "Deployed without an identity header"}},
)
async def me(user: CurrentUser) -> UserRead:
    return user

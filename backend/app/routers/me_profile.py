from datetime import date

from fastapi import APIRouter, HTTPException
from sqlalchemy import func

from app.deps import CurrentUser, Session, Today
from app.identity import is_valid_email
from app.models import Consultant
from app.routers.consultants import load_consultant_detail
from app.schemas import (
    AllocationMonthRead,
    AllocationRead,
    AssignmentRead,
    ErrorRead,
    MeProfileRead,
)

router = APIRouter(prefix="/me", tags=["me"])

MONTHS_BACK, MONTHS_AHEAD = 6, 5  # the timeline: 12 months around today's month


def _month_start(today: date, offset: int) -> date:
    index = today.year * 12 + (today.month - 1) + offset
    return date(index // 12, index % 12 + 1, 1)


def allocation_for(assignments: list[AssignmentRead], today: date) -> AllocationRead:
    """Pure: today's load (end date inclusive) and the month-by-month sum of overlapping loads."""
    current = sum(a.allocation_pct for a in assignments if a.start_date <= today <= a.end_date)
    timeline = []
    for offset in range(-MONTHS_BACK, MONTHS_AHEAD + 1):
        first, next_first = _month_start(today, offset), _month_start(today, offset + 1)
        # overlaps the month when it starts before the month ends and ends on/after its first day
        total = sum(
            a.allocation_pct
            for a in assignments
            if a.start_date < next_first and a.end_date >= first
        )
        timeline.append(
            AllocationMonthRead(month=f"{first.year:04d}-{first.month:02d}", allocation_pct=total)
        )
    return AllocationRead(
        as_of=today,
        current_allocation_pct=current,
        capacity_pct=max(0, 100 - current),
        timeline=timeline,
    )


@router.get(
    "/profile",
    response_model=MeProfileRead,
    status_code=200,
    summary="My own consultant profile",
    description=(
        "The caller is identified by the server-side identity only (the forwarded email, "
        "matched case-insensitively to a consultant); no id is accepted from the client."
    ),
    responses={
        401: {"model": ErrorRead, "description": "Deployed without an identity header"},
        404: {"model": ErrorRead, "description": "No consultant has the caller's email"},
    },
)
async def my_profile(user: CurrentUser, session: Session, today: Today) -> MeProfileRead:
    email = (user.email or "").strip().lower()
    # The header is untrusted input: anything not shaped like an email is "no match" and is never
    # used in a query.
    detail = (
        await load_consultant_detail(session, today, func.lower(Consultant.email) == email)
        if is_valid_email(email)
        else None
    )
    if detail is None:
        raise HTTPException(status_code=404, detail="No consultant profile for you yet")
    return MeProfileRead(
        consultant=detail,
        sent_pending=sum(r.status == "open" for r in detail.requests_made),
        received_pending=sum(r.status == "open" for r in detail.requests_received),
        allocation=allocation_for(detail.assignments, today),
    )

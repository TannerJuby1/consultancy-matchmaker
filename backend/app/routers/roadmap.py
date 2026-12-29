from fastapi import APIRouter

from app.schemas import RoadmapItemRead, RoadmapRead

router = APIRouter(prefix="/roadmap", tags=["roadmap"])

# The app is read-only by design; these are the write features that would come next.
_ITEMS = [
    RoadmapItemRead(
        id="request-expert-session",
        title="Request an expert session",
        description="Ask a consultant with the right skill for a session or a review.",
        status="planned",
    ),
    RoadmapItemRead(
        id="respond-to-request",
        title="Accept or decline a request",
        description="Experts respond to incoming requests, which feeds response-time analytics.",
        status="planned",
    ),
    RoadmapItemRead(
        id="update-skills",
        title="Update my skills",
        description="Consultants keep their own proficiency and experience current.",
        status="planned",
    ),
]


@router.get("", response_model=RoadmapRead, status_code=200, summary="Planned write features")
async def roadmap() -> RoadmapRead:
    """Intentionally has no paging envelope (total/limit/offset): it is a short static list.

    The paged list endpoints cap `offset` at 1,000,000 (see `app/deps.py`).
    """
    return RoadmapRead(items=_ITEMS)

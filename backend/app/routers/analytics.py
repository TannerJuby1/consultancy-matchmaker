import logging
from typing import Annotated, TypeVar

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ValidationError

from app.schemas import (
    CollabFlowList,
    CollabFlowRead,
    DemandSupplyList,
    DemandSupplyRead,
    ErrorRead,
    SkillCoverageList,
    SkillCoverageRead,
)
from app.warehouse import Warehouse, WarehouseUnavailable, get_warehouse

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/analytics",
    tags=["analytics"],
    responses={503: {"model": ErrorRead, "description": "Warehouse unavailable"}},
)

Wh = Annotated[Warehouse, Depends(get_warehouse)]
Row = TypeVar("Row", bound=BaseModel)


async def _load(warehouse: Warehouse, table: str, model: type[Row]) -> list[Row]:
    """Gold rows as validated models. A row that breaks the model's bounds is bad warehouse
    data: same sanitized 503 as an outage (only the class is logged; the message holds values)."""
    rows = await warehouse.gold(table)
    try:
        return [model.model_validate(row) for row in rows]
    except ValidationError as exc:
        logger.warning("gold rows invalid: %s (%s)", type(exc).__name__, table)
        raise WarehouseUnavailable from None


@router.get(
    "/skill-coverage",
    response_model=SkillCoverageList,
    status_code=200,
    summary="Consultants per skill and office",
)
async def skill_coverage(warehouse: Wh) -> SkillCoverageList:
    items = await _load(warehouse, "gold_skill_coverage", SkillCoverageRead)
    items.sort(key=lambda i: (i.skill, i.office))
    return SkillCoverageList(items=items)


@router.get(
    "/demand-supply",
    response_model=DemandSupplyList,
    status_code=200,
    summary="Requests (demand) versus consultants at proficiency >= 3 (supply), per skill",
)
async def demand_supply(warehouse: Wh) -> DemandSupplyList:
    items = await _load(warehouse, "gold_skill_demand_supply", DemandSupplyRead)
    items.sort(key=lambda i: (-i.request_count, i.skill))
    return DemandSupplyList(items=items)


@router.get(
    "/collab-flow",
    response_model=CollabFlowList,
    status_code=200,
    summary="Requests from requester office to expert office, by status",
)
async def collab_flow(warehouse: Wh) -> CollabFlowList:
    items = await _load(warehouse, "gold_collab_flow", CollabFlowRead)
    items.sort(key=lambda i: (i.requester_office, i.expert_office, i.status))
    return CollabFlowList(items=items)

from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.repositories.calls_repository import get_call_by_conversation_id
from app.schemas.call import CallOut
from app.schemas.dashboard import CallDetailOut, DashboardFilters, PaginatedCalls, dashboard_filters_query
from app.services.dashboard_service import get_filtered_rows
from app.utils.region import derive_region

router = APIRouter(prefix="/calls", tags=["calls"])

SORTABLE_COLUMNS = {
    "start_time",
    "call_duration_secs",
    "outcome",
    "company_name",
    "full_name",
    "attempt_number",
}


@router.get("", response_model=PaginatedCalls)
async def get_calls(
    filters: DashboardFilters = Depends(dashboard_filters_query),
    sort_by: Literal[
        "start_time", "call_duration_secs", "outcome", "company_name", "full_name", "attempt_number"
    ] = Query(default="start_time"),
    sort_dir: Literal["asc", "desc"] = Query(default="desc"),
    limit: int = Query(50, le=500, ge=1),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    """Backs the dashboard's lead-level detail table: same filter set as
    /dashboard/summary, plus sorting and pagination. Sorting/pagination run
    in Python (see dashboard_service module docstring for why) -- fine at
    current data volume, revisit if this table grows past ~100k rows.
    """
    rows = await get_filtered_rows(db, filters)

    reverse = sort_dir == "desc"
    non_null_rows = [r for r in rows if getattr(r, sort_by) is not None]
    null_rows = [r for r in rows if getattr(r, sort_by) is None]
    non_null_rows.sort(key=lambda r: getattr(r, sort_by), reverse=reverse)
    rows = non_null_rows + null_rows

    total = len(rows)
    page = rows[offset : offset + limit]

    items = [
        CallDetailOut(
            conversation_id=r.conversation_id,
            full_name=r.full_name,
            company_name=r.company_name,
            industry=r.industry,
            outcome=r.outcome,
            call_connected=r.call_connected,
            call_duration_secs=r.call_duration_secs,
            lead_intent=r.lead_intent,
            start_time=r.start_time,
            campaign=r.campaign,
            region=derive_region(r.phone_number),
            sales_owner=r.sales_owner,
            attempt_number=r.attempt_number,
            call_summary=r.call_summary,
        )
        for r in page
    ]

    return PaginatedCalls(items=items, total=total, limit=limit, offset=offset)


@router.get("/{conversation_id}", response_model=CallOut)
async def get_call(conversation_id: str, db: AsyncSession = Depends(get_db)):
    call = await get_call_by_conversation_id(db, conversation_id)
    if call is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Call not found")
    return CallOut.model_validate(call)

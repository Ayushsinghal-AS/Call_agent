from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.schemas.dashboard import DashboardFilters, DashboardSummary, FilterOptions, dashboard_filters_query
from app.services.dashboard_service import build_summary, get_filter_options, get_filtered_rows

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/filter-options", response_model=FilterOptions)
async def filter_options(db: AsyncSession = Depends(get_db)):
    """Distinct values for every filter dropdown, computed from the full
    (unfiltered) dataset -- populates the filter bar on page load."""
    return await get_filter_options(db)


@router.get("/summary", response_model=DashboardSummary)
async def summary(
    filters: DashboardFilters = Depends(dashboard_filters_query),
    db: AsyncSession = Depends(get_db),
):
    """KPIs, funnel, and every chart's data for the given filter set, all
    computed from the same underlying row set so the numbers are always
    mutually consistent."""
    rows = await get_filtered_rows(db, filters)
    return build_summary(rows)

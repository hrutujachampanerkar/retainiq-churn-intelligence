"""Dashboard overview KPI & trend endpoint."""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.analytics.kpis import compute_dashboard_overview
from app.database.session import get_db
from app.schemas.api import DashboardOverviewResponse

router = APIRouter(tags=["Dashboard"])


@router.get("/dashboard/overview", response_model=DashboardOverviewResponse)
def dashboard_overview(
    segment: Optional[str] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    channel: Optional[str] = Query(default=None),
    months: int = Query(default=12, ge=3, le=36),
    db: Session = Depends(get_db),
):
    return compute_dashboard_overview(
        db,
        segment=segment,
        risk_category=risk_category,
        channel=channel,
        months=months,
    )

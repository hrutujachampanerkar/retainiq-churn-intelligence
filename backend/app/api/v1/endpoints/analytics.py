"""Analytics endpoints (RFM analysis)."""

from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.analytics.rfm import build_rfm_summary
from app.database.session import get_db

router = APIRouter(tags=["Analytics"])


@router.get("/analytics/rfm")
def get_rfm_analytics(
    risk_category: Optional[str] = Query(default=None),
    channel: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    return build_rfm_summary(db, risk_filter=risk_category, channel_filter=channel)

"""Retention recommendations and financial ROI simulator endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.models import ChurnLabel
from app.database.session import get_db
from app.recommendations.engine import get_segment_playbooks, simulate_financial_impact
from app.schemas.api import SimulatorRequest, SimulatorResponse

router = APIRouter(tags=["Recommendations"])


@router.get("/recommendations")
def list_playbooks(db: Session = Depends(get_db)):
    playbooks = get_segment_playbooks()
    # Attach live customer counts & exposed revenue from DB
    counts = (
        db.query(
            ChurnLabel.risk_category,
            func.count(ChurnLabel.id),
            func.sum(ChurnLabel.revenue_at_risk),
            func.avg(ChurnLabel.clv_estimate),
        )
        .group_by(ChurnLabel.risk_category)
        .all()
    )
    stats_map = {
        r[0]: {
            "customer_count": int(r[1] or 0),
            "revenue_at_risk": round(float(r[2] or 0.0), 2),
            "avg_clv": round(float(r[3] or 0.0), 2),
        }
        for r in counts
    }
    for pb in playbooks:
        st = stats_map.get(pb["risk_category"], {"customer_count": 0, "revenue_at_risk": 0.0, "avg_clv": 0.0})
        pb.update(st)
    return {"playbooks": playbooks}


@router.post("/recommendations/simulate", response_model=SimulatorResponse)
def simulate_roi(req: SimulatorRequest):
    return simulate_financial_impact(
        num_targeted=req.num_targeted,
        response_rate=req.response_rate,
        retention_rate=req.retention_rate,
        avg_customer_value=req.avg_customer_value,
        discount_pct=req.discount_pct,
        campaign_cost_per_customer=req.campaign_cost_per_customer,
    )

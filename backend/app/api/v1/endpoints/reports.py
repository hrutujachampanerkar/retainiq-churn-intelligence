"""Executive summary PDF report endpoint."""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.analytics.kpis import compute_dashboard_overview
from app.core.config import settings
from app.database.session import get_db
from app.ml.predictor import try_load_model
from app.reports.executive import generate_executive_report

router = APIRouter(tags=["Reports"])


@router.get("/reports/executive-summary")
def download_executive_summary(
    format: str = Query(default="pdf"),
    segment: str | None = Query(default=None),
    risk_category: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    metrics = compute_dashboard_overview(db, segment=segment, risk_category=risk_category, months=12)
    _, metadata = try_load_model()
    churn_analysis = {"model_metadata": metadata or {}}

    reports_dir = settings.resolve_path(settings.REPORTS_DIR)
    reports_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    out_file = reports_dir / f"retainiq_executive_summary_{stamp}.pdf"
    generate_executive_report(metrics, churn_analysis, out_file)

    return FileResponse(
        path=str(out_file),
        media_type="application/pdf",
        filename=f"RetainIQ_Executive_Summary_{stamp}.pdf",
    )

"""Data quality report & overall pipeline status endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.pipeline.status import get_pipeline_status
from app.quality.monitor import get_data_quality_report

router = APIRouter(tags=["Monitoring"])


@router.get("/quality/report")
def quality_report(db: Session = Depends(get_db)):
    return get_data_quality_report(db)


@router.get("/pipeline/status")
def pipeline_status(db: Session = Depends(get_db)):
    return get_pipeline_status(db)

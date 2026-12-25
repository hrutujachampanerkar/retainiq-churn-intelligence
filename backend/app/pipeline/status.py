"""Pipeline orchestration: sync, reprocess RFM + ML, and report overall health."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any, Dict

from sqlalchemy.orm import Session

from app.analytics.features import build_training_dataset
from app.analytics.rfm import calculate_rfm, persist_rfm_scores
from app.core.config import settings
from app.data_ingestion.connectors import (
    ingest_dataframe,
    load_from_bigquery_stub,
    load_orders_dataframe,
    read_dataframe_from_path,
)
from app.database.models import ModelRun
from app.ml.predictor import score_and_persist_all_customers, try_load_model
from app.ml.trainer import train_from_labeled_df
from app.quality.monitor import get_data_quality_report


def get_pipeline_status(db: Session) -> Dict[str, Any]:
    """Return unified system health across DB, quality checks, and ML model."""
    quality = get_data_quality_report(db)
    model, metadata = try_load_model()

    latest_run = (
        db.query(ModelRun)
        .filter(ModelRun.is_active.is_(True))
        .order_by(ModelRun.trained_at.desc())
        .first()
    )

    model_status: Dict[str, Any] = {
        "trained": model is not None and metadata is not None,
        "model_name": metadata.get("model_name") if metadata else None,
        "model_version": metadata.get("model_version") if metadata else None,
        "last_trained": metadata.get("trained_at") if metadata else (latest_run.trained_at.isoformat() if latest_run else None),
        "metrics": metadata.get("best_metrics") if metadata else None,
        "observation_date": metadata.get("observation_date") if metadata else None,
        "horizon_days": metadata.get("horizon_days") if metadata else settings.CHURN_HORIZON_DAYS,
    }

    overall_status = "operational"
    if quality["total_records"] == 0:
        overall_status = "awaiting_data"
    elif not model_status["trained"]:
        overall_status = "needs_training"
    elif quality["status"] == "warning":
        overall_status = "degraded"

    return {
        "status": overall_status,
        "database_engine": "sqlite" if settings.is_sqlite else "postgresql",
        "data_quality": quality,
        "model_status": model_status,
        "bigquery_connector": load_from_bigquery_stub(),
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }


def run_reprocess_pipeline(db: Session, retrain_model: bool = True) -> Dict[str, Any]:
    """Recompute RFM scores, optionally retrain ML models, and refresh churn scores."""
    orders_df = load_orders_dataframe(db)
    if orders_df.empty:
        return {"status": "empty", "message": "No orders in database to process."}

    rfm_df = calculate_rfm(orders_df)
    rfm_count = persist_rfm_scores(db, rfm_df)

    model, metadata = try_load_model()
    ground_truth_map: Dict[str, int] = {}

    if retrain_model or model is None:
        labeled_df, obs_date = build_training_dataset(orders_df, horizon_days=settings.CHURN_HORIZON_DAYS)
        if not labeled_df.empty and labeled_df["is_churned"].nunique() > 1:
            results, metadata = train_from_labeled_df(
                labeled_df,
                observation_date=obs_date.strftime("%Y-%m-%d"),
                horizon_days=int(labeled_df["horizon_days"].iloc[0]),
            )
            ground_truth_map = dict(zip(labeled_df["customer_id"], labeled_df["is_churned"].astype(int)))
            persist_model_run(db, metadata)
            model, metadata = try_load_model()

    scored_count = 0
    if model is not None and metadata is not None:
        scored_count = score_and_persist_all_customers(db, orders_df, model, metadata, ground_truth_map=ground_truth_map)

    return {
        "status": "success",
        "rfm_customers_updated": rfm_count,
        "churn_customers_scored": scored_count,
        "model_name": metadata.get("model_name") if metadata else None,
        "model_version": metadata.get("model_version") if metadata else None,
        "best_roc_auc": metadata.get("best_metrics", {}).get("roc_auc") if metadata else None,
    }


def sync_default_dataset(db: Session, replace_existing: bool = True) -> Dict[str, Any]:
    """Load DATA_PATH from disk, validate, ingest into DB, and run full processing."""
    data_path = settings.resolve_path(settings.DATA_PATH)
    if not data_path.exists():
        return {"status": "failed", "message": f"Default dataset not found at {data_path}"}

    raw_df = read_dataframe_from_path(data_path)
    ingest_res = ingest_dataframe(
        db,
        raw_df,
        source_name=data_path.name,
        source_type=data_path.suffix.lstrip(".") or "parquet",
        replace_existing=replace_existing,
    )
    if ingest_res["status"] != "success":
        return ingest_res

    proc_res = run_reprocess_pipeline(db, retrain_model=True)
    return {
        "status": "success",
        "ingestion": ingest_res,
        "processing": proc_res,
    }


def persist_model_run(db: Session, metadata: Dict[str, Any]) -> ModelRun:
    """Save model run metadata to DB and mark previous runs inactive."""
    db.query(ModelRun).update({"is_active": False})
    best = metadata["best_metrics"]
    run = ModelRun(
        model_name=metadata["model_name"],
        model_version=metadata["model_version"],
        roc_auc=float(best["roc_auc"]),
        accuracy=float(best["accuracy"]),
        precision=float(best["precision"]),
        recall=float(best["recall"]),
        f1=float(best["f1"]),
        train_samples=int(metadata["train_samples"]),
        test_samples=int(metadata["test_samples"]),
        churn_rate_train=float(metadata["churn_rate_train"]),
        metrics_json=json.dumps(metadata["model_comparison"]),
        feature_importance_json=json.dumps(metadata["feature_importance"]),
        metadata_json=json.dumps({
            "observation_date": metadata.get("observation_date"),
            "horizon_days": metadata.get("horizon_days"),
            "churn_rate_test": metadata.get("churn_rate_test"),
            "best_metrics": best,
        }),
        is_active=True,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run

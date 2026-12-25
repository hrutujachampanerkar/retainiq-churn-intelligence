"""ML model training, metrics, prediction, batch scores, and SHAP importance endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc
from sqlalchemy.orm import Session

from app.analytics.features import build_training_dataset
from app.core.config import settings
from app.data_ingestion.connectors import load_orders_dataframe
from app.database.models import ChurnLabel, Customer, RFMScore
from app.database.session import get_db
from app.ml.predictor import (
    assign_risk_category,
    predict_churn,
    score_and_persist_all_customers,
    try_load_model,
)
from app.ml.shap_explainer import explain_customer, get_global_feature_importance
from app.ml.trainer import train_from_labeled_df
from app.pipeline.status import persist_model_run
from app.schemas.api import PredictRequest, PredictResponse

router = APIRouter(tags=["ML Model"])


@router.post("/model/train")
def train_model_endpoint(db: Session = Depends(get_db)):
    orders_df = load_orders_dataframe(db)
    if orders_df.empty:
        raise HTTPException(status_code=400, detail="No transaction data found. Upload or seed data first.")

    labeled_df, obs_date = build_training_dataset(orders_df, horizon_days=settings.CHURN_HORIZON_DAYS)
    if labeled_df.empty or labeled_df["is_churned"].nunique() < 2:
        raise HTTPException(status_code=400, detail="Insufficient historical spread to construct churn labels.")

    results, metadata = train_from_labeled_df(
        labeled_df,
        observation_date=obs_date.strftime("%Y-%m-%d"),
        horizon_days=int(labeled_df["horizon_days"].iloc[0]),
    )
    persist_model_run(db, metadata)

    model, loaded_meta = try_load_model()
    gt_map = dict(zip(labeled_df["customer_id"], labeled_df["is_churned"].astype(int)))
    scored = score_and_persist_all_customers(db, orders_df, model, loaded_meta, ground_truth_map=gt_map)

    return {
        "status": "success",
        "best_model": metadata["model_name"],
        "model_version": metadata["model_version"],
        "customers_scored": scored,
        "best_metrics": metadata["best_metrics"],
        "model_comparison": results,
    }


@router.get("/model/metrics")
def get_model_metrics():
    _, metadata = try_load_model()
    if metadata is None:
        raise HTTPException(status_code=404, detail="No trained model found. Call POST /api/model/train first.")
    return {
        "model_name": metadata["model_name"],
        "model_version": metadata["model_version"],
        "trained_at": metadata["trained_at"],
        "observation_date": metadata.get("observation_date"),
        "horizon_days": metadata.get("horizon_days", 90),
        "train_samples": metadata["train_samples"],
        "test_samples": metadata["test_samples"],
        "churn_rate_train": metadata["churn_rate_train"],
        "churn_rate_test": metadata.get("churn_rate_test"),
        "best_metrics": metadata["best_metrics"],
        "model_comparison": metadata["model_comparison"],
    }


@router.post("/model/predict", response_model=PredictResponse)
def predict_single_customer(req: PredictRequest):
    model, metadata = try_load_model()
    if model is None or metadata is None:
        raise HTTPException(status_code=404, detail="No trained model found. Train a model first.")

    feat_dict = req.model_dump()
    pred = predict_churn(model, feat_dict, metadata.get("feature_columns"))
    expl = explain_customer(model, metadata, feat_dict, top_k=3)
    prob = pred["probability"]
    note = (
        f"Estimated {prob*100:.1f}% probability of churning within next "
        f"{metadata.get('horizon_days', 90)} days ({assign_risk_category(prob)} tier)."
    )
    return PredictResponse(
        probability=prob,
        risk_category=pred["risk_category"],
        expected_loss_note=note,
        top_factors=expl["all_contributions"][:6],
    )


@router.get("/model/predictions")
def get_batch_predictions(
    limit: int = Query(default=25, ge=1, le=500),
    risk_category: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = (
        db.query(ChurnLabel, Customer, RFMScore)
        .join(Customer, ChurnLabel.customer_id == Customer.customer_id)
        .outerjoin(RFMScore, ChurnLabel.customer_id == RFMScore.customer_id)
    )
    if risk_category and risk_category != "All":
        query = query.filter(ChurnLabel.risk_category == risk_category)

    rows = query.order_by(desc(ChurnLabel.churn_probability), desc(ChurnLabel.revenue_at_risk)).limit(limit).all()
    return {
        "count": len(rows),
        "predictions": [
            {
                "customer_id": ch.customer_id,
                "segment": rfm.segment if rfm else "Unscored",
                "recency": rfm.recency if rfm else 0,
                "frequency": rfm.frequency if rfm else c.total_orders,
                "monetary": round(rfm.monetary if rfm else c.total_spent, 2),
                "churn_probability": round(ch.churn_probability, 4),
                "risk_category": ch.risk_category,
                "clv_estimate": round(ch.clv_estimate, 2),
                "revenue_at_risk": round(ch.revenue_at_risk, 2),
                "model_version": ch.model_version,
            }
            for ch, c, rfm in rows
        ],
    }


@router.get("/model/feature-importance")
def get_feature_importance():
    _, metadata = try_load_model()
    if metadata is None:
        raise HTTPException(status_code=404, detail="No trained model found.")
    return get_global_feature_importance(metadata)

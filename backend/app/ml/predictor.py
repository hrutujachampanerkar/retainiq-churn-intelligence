"""Model loading, risk categorization, single & batch churn prediction."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.analytics.features import FEATURE_COLUMNS, compute_features_as_of, estimate_clv
from app.core.config import settings
from app.database.models import ChurnLabel


def assign_risk_category(probability: float) -> str:
    """Assign risk tier using prompt thresholds: <0.3 Low, 0.3-0.6 Medium, 0.6-0.8 High, >0.8 Critical."""
    if probability < 0.30:
        return "Low"
    if probability < 0.60:
        return "Medium"
    if probability <= 0.80:
        return "High"
    return "Critical"


def load_model(model_path: str | Path | None = None) -> Tuple[Any, Dict[str, Any]]:
    """Load persisted churn model bundle from disk."""
    path = Path(model_path) if model_path else settings.resolve_path(settings.MODEL_PATH)
    if not path.exists():
        raise FileNotFoundError(f"Trained churn model not found at {path}. Run /api/model/train first.")
    bundle = joblib.load(path)
    return bundle["model"], bundle["metadata"]


def try_load_model(model_path: str | Path | None = None) -> Tuple[Optional[Any], Optional[Dict[str, Any]]]:
    try:
        return load_model(model_path)
    except Exception:
        return None, None


def predict_churn(model: Any, customer_data: Dict[str, Any], feature_columns: list[str] | None = None) -> Dict[str, Any]:
    """Predict churn probability and risk category for a single customer feature dict."""
    cols = feature_columns or FEATURE_COLUMNS
    row = {col: float(customer_data.get(col, 0.0) or 0.0) for col in cols}
    X = pd.DataFrame([row], columns=cols)
    prob = float(np.clip(model.predict_proba(X)[0, 1], 0.0, 1.0))
    return {
        "probability": round(prob, 4),
        "risk_category": assign_risk_category(prob),
    }


def predict_batch(model: Any, df: pd.DataFrame, feature_columns: list[str] | None = None) -> pd.DataFrame:
    """Score a DataFrame of customers and append churn_probability and risk_category."""
    cols = feature_columns or FEATURE_COLUMNS
    out = df.copy()
    X = out[cols].fillna(0.0).astype(float)
    probs = np.clip(model.predict_proba(X)[:, 1], 0.0, 1.0)
    out["churn_probability"] = np.round(probs, 4)
    out["risk_category"] = [assign_risk_category(float(p)) for p in probs]
    return out


def score_and_persist_all_customers(
    db: Session,
    orders_df: pd.DataFrame,
    model: Any,
    metadata: Dict[str, Any],
    ground_truth_map: Optional[Dict[str, int]] = None,
) -> int:
    """Compute live features for every customer, score with trained model, persist to churn_labels."""
    if orders_df.empty:
        return 0

    snapshot_dt = orders_df["order_date"].max()
    feat_df = compute_features_as_of(orders_df, snapshot_dt)
    scored = predict_batch(model, feat_df, metadata.get("feature_columns", FEATURE_COLUMNS))
    scored["clv_estimate"] = estimate_clv(scored)
    scored["revenue_at_risk"] = np.round(scored["clv_estimate"] * scored["churn_probability"], 2)

    db.query(ChurnLabel).delete()
    db.flush()

    now = datetime.now(timezone.utc)
    obs_date_str = metadata.get("observation_date")
    obs_date = pd.to_datetime(obs_date_str).date() if obs_date_str else snapshot_dt.date()
    horizon = int(metadata.get("horizon_days", settings.CHURN_HORIZON_DAYS))
    version = str(metadata.get("model_version", "v1"))

    rows = []
    for rec in scored.to_dict(orient="records"):
        cid = str(rec["customer_id"])
        gt = ground_truth_map.get(cid) if ground_truth_map else None
        rows.append({
            "customer_id": cid,
            "observation_date": obs_date,
            "horizon_days": horizon,
            "is_churned": bool(gt) if gt is not None else None,
            "churn_probability": float(rec["churn_probability"]),
            "risk_category": str(rec["risk_category"]),
            "clv_estimate": float(rec["clv_estimate"]),
            "revenue_at_risk": float(rec["revenue_at_risk"]),
            "model_version": version,
            "scored_at": now,
        })

    chunk = 5000
    for i in range(0, len(rows), chunk):
        db.bulk_insert_mappings(ChurnLabel, rows[i : i + chunk])
    db.commit()
    return len(rows)

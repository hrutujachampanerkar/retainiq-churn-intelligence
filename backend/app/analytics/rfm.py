"""RFM (Recency, Frequency, Monetary) scoring and customer segmentation."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sqlalchemy.orm import Session

from app.database.models import Customer, RFMScore


SEGMENT_ORDER = [
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "New Customers",
    "Promising",
    "Need Attention",
    "About To Sleep",
    "At Risk",
    "Can't Lose Them",
    "Hibernating",
]

SEGMENT_DESCRIPTIONS: Dict[str, str] = {
    "Champions": "Bought recently, buy often, and spend the most.",
    "Loyal Customers": "Consistent repeat buyers responsive to loyalty rewards.",
    "Potential Loyalists": "Recent buyers with above-average spend and growing cadence.",
    "New Customers": "First-time or very recent adopters needing strong onboarding.",
    "Promising": "Recent shoppers who have not yet established repeat cadence.",
    "Need Attention": "Above-average history, but recency is slipping.",
    "About To Sleep": "Below-average recency and frequency; risk of drifting away.",
    "At Risk": "Previously valuable customers who have not purchased in a long time.",
    "Can't Lose Them": "High-value historical spenders gone quiet — urgent win-back target.",
    "Hibernating": "Long inactive, low-frequency, lower-spend cohort.",
}

SEGMENT_COLORS: Dict[str, str] = {
    "Champions": "#10b981",
    "Loyal Customers": "#0ea5e9",
    "Potential Loyalists": "#6366f1",
    "New Customers": "#22d3ee",
    "Promising": "#8b5cf6",
    "Need Attention": "#f59e0b",
    "About To Sleep": "#fb923c",
    "At Risk": "#f97316",
    "Can't Lose Them": "#ef4444",
    "Hibernating": "#94a3b8",
}


def _quantile_score(series: pd.Series, ascending: bool = True) -> pd.Series:
    """Assign robust percentile-based scores 1..5 even when ties are common."""
    n = len(series)
    if n == 0:
        return pd.Series(dtype=int)
    if n == 1 or series.nunique() <= 1:
        return pd.Series([3] * n, index=series.index, dtype=int)

    ranks = series.rank(method="first", ascending=ascending)
    pct = (ranks - 1) / max(n - 1, 1)
    scores = np.floor(pct * 5).astype(int).clip(0, 4) + 1
    return scores.astype(int)


def map_rfm_segment(r: int, f: int, m: int) -> str:
    """Map R, F, M scores (1-5) into standard business RFM segments."""
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 4:
        return "Loyal Customers"
    if r >= 4 and f in (2, 3):
        return "Potential Loyalists"
    if r == 5 and f == 1:
        return "New Customers"
    if r == 4 and f == 1:
        return "Promising"
    if r == 3 and f == 3:
        return "Need Attention"
    if r in (2, 3) and f <= 2:
        return "About To Sleep"
    if r <= 2 and f >= 4 and m >= 4:
        return "Can't Lose Them"
    if r <= 2 and f >= 3:
        return "At Risk"
    return "Hibernating"


def calculate_rfm(df: pd.DataFrame, reference_date: pd.Timestamp | None = None) -> pd.DataFrame:
    """Calculate RFM metrics, 1-5 percentile scores, codes, and segments.

    Expects columns: customer_id, order_date, amount (and optionally order_id).
    """
    if df.empty:
        return pd.DataFrame(columns=[
            "customer_id", "recency", "frequency", "monetary",
            "r_score", "f_score", "m_score", "rfm_code", "rfm_total",
            "segment", "snapshot_date",
        ])

    work = df.copy()
    work["order_date"] = pd.to_datetime(work["order_date"])
    if reference_date is None:
        reference_date = work["order_date"].max() + pd.Timedelta(days=1)
    else:
        reference_date = pd.Timestamp(reference_date)

    freq_col = "order_id" if "order_id" in work.columns else "order_date"
    rfm = work.groupby("customer_id", as_index=False).agg(
        last_order=("order_date", "max"),
        frequency=(freq_col, "nunique" if freq_col == "order_id" else "count"),
        monetary=("amount", "sum"),
    )
    rfm["recency"] = (reference_date - rfm["last_order"]).dt.days.clip(lower=0).astype(int)
    rfm["frequency"] = rfm["frequency"].astype(int)
    rfm["monetary"] = rfm["monetary"].round(2)

    # Lower recency (more recent) gets higher score
    rfm["r_score"] = _quantile_score(rfm["recency"], ascending=False)
    rfm["f_score"] = _quantile_score(rfm["frequency"], ascending=True)
    rfm["m_score"] = _quantile_score(rfm["monetary"], ascending=True)

    rfm["rfm_code"] = (
        rfm["r_score"].astype(str) + rfm["f_score"].astype(str) + rfm["m_score"].astype(str)
    )
    rfm["rfm_total"] = (rfm["r_score"] + rfm["f_score"] + rfm["m_score"]).astype(int)
    rfm["segment"] = [
        map_rfm_segment(int(r), int(f), int(m))
        for r, f, m in zip(rfm["r_score"], rfm["f_score"], rfm["m_score"])
    ]
    rfm["snapshot_date"] = (reference_date - pd.Timedelta(days=1)).date()
    return rfm.drop(columns=["last_order"])


def persist_rfm_scores(db: Session, rfm_df: pd.DataFrame) -> int:
    """Replace persisted rfm_scores table with freshly calculated RFM scores."""
    db.query(RFMScore).delete()
    db.flush()

    now = datetime.now(timezone.utc)
    rows = [
        {
            "customer_id": str(rec["customer_id"]),
            "recency": int(rec["recency"]),
            "frequency": int(rec["frequency"]),
            "monetary": float(rec["monetary"]),
            "r_score": int(rec["r_score"]),
            "f_score": int(rec["f_score"]),
            "m_score": int(rec["m_score"]),
            "rfm_code": str(rec["rfm_code"]),
            "rfm_total": int(rec["rfm_total"]),
            "segment": str(rec["segment"]),
            "snapshot_date": rec["snapshot_date"],
            "calculated_at": now,
        }
        for rec in rfm_df.to_dict(orient="records")
    ]
    if rows:
        chunk = 5000
        for i in range(0, len(rows), chunk):
            db.bulk_insert_mappings(RFMScore, rows[i : i + chunk])
    db.commit()
    return len(rows)


def build_rfm_summary(db: Session, risk_filter: str | None = None, channel_filter: str | None = None) -> Dict[str, Any]:
    """Return aggregated RFM summary for charts, heatmap, and segment cards."""
    from app.database.models import ChurnLabel

    query = (
        db.query(
            RFMScore.customer_id,
            RFMScore.recency,
            RFMScore.frequency,
            RFMScore.monetary,
            RFMScore.r_score,
            RFMScore.f_score,
            RFMScore.m_score,
            RFMScore.segment,
            RFMScore.rfm_total,
            Customer.acquisition_channel,
            ChurnLabel.churn_probability,
            ChurnLabel.risk_category,
            ChurnLabel.revenue_at_risk,
        )
        .join(Customer, RFMScore.customer_id == Customer.customer_id)
        .outerjoin(ChurnLabel, RFMScore.customer_id == ChurnLabel.customer_id)
    )
    if risk_filter and risk_filter != "All":
        query = query.filter(ChurnLabel.risk_category == risk_filter)
    if channel_filter and channel_filter != "All":
        query = query.filter(Customer.acquisition_channel == channel_filter)

    rows = query.all()
    if not rows:
        return {"segments": [], "matrix": [], "total_customers": 0, "total_revenue": 0.0}

    df = pd.DataFrame(
        rows,
        columns=[
            "customer_id", "recency", "frequency", "monetary",
            "r_score", "f_score", "m_score", "segment", "rfm_total",
            "channel", "churn_probability", "risk_category", "revenue_at_risk",
        ],
    )
    df["churn_probability"] = df["churn_probability"].fillna(0.0)
    df["revenue_at_risk"] = df["revenue_at_risk"].fillna(0.0)

    total_customers = len(df)
    total_revenue = float(df["monetary"].sum())

    seg_agg = df.groupby("segment", as_index=False).agg(
        customer_count=("customer_id", "count"),
        total_revenue=("monetary", "sum"),
        avg_monetary=("monetary", "mean"),
        avg_recency=("recency", "mean"),
        avg_frequency=("frequency", "mean"),
        avg_churn_prob=("churn_probability", "mean"),
        revenue_at_risk=("revenue_at_risk", "sum"),
    )
    order_map = {s: idx for idx, s in enumerate(SEGMENT_ORDER)}
    seg_agg["sort_idx"] = seg_agg["segment"].map(order_map).fillna(99)
    seg_agg = seg_agg.sort_values("sort_idx")

    segments: List[Dict[str, Any]] = []
    for rec in seg_agg.to_dict(orient="records"):
        seg = rec["segment"]
        segments.append({
            "segment": seg,
            "description": SEGMENT_DESCRIPTIONS.get(seg, ""),
            "color": SEGMENT_COLORS.get(seg, "#64748b"),
            "customer_count": int(rec["customer_count"]),
            "customer_pct": round(float(rec["customer_count"]) / max(total_customers, 1) * 100.0, 1),
            "total_revenue": round(float(rec["total_revenue"]), 2),
            "revenue_pct": round(float(rec["total_revenue"]) / max(total_revenue, 1.0) * 100.0, 1),
            "avg_monetary": round(float(rec["avg_monetary"]), 2),
            "avg_recency": round(float(rec["avg_recency"]), 1),
            "avg_frequency": round(float(rec["avg_frequency"]), 1),
            "avg_churn_prob": round(float(rec["avg_churn_prob"]), 4),
            "revenue_at_risk": round(float(rec["revenue_at_risk"]), 2),
        })

    # 5x5 R vs F heatmap matrix
    matrix_agg = df.groupby(["r_score", "f_score"], as_index=False).agg(
        count=("customer_id", "count"),
        avg_monetary=("monetary", "mean"),
        avg_churn_prob=("churn_probability", "mean"),
    )
    matrix_map = {
        (int(r["r_score"]), int(r["f_score"])): r
        for r in matrix_agg.to_dict(orient="records")
    }
    matrix = []
    for r in range(5, 0, -1):
        for f in range(1, 6):
            cell = matrix_map.get((r, f))
            matrix.append({
                "r_score": r,
                "f_score": f,
                "count": int(cell["count"]) if cell else 0,
                "avg_monetary": round(float(cell["avg_monetary"]), 2) if cell else 0.0,
                "avg_churn_prob": round(float(cell["avg_churn_prob"]), 4) if cell else 0.0,
                "segment": map_rfm_segment(r, f, max(1, min(5, round((r + f) / 2)))),
            })

    return {
        "total_customers": total_customers,
        "total_revenue": round(total_revenue, 2),
        "segments": segments,
        "matrix": matrix,
    }

"""Customer listing, detail view (with SHAP + recommendations), and CSV export."""

from __future__ import annotations

import csv
import io
import math
from typing import Optional

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import asc, desc, or_
from sqlalchemy.orm import Session

from app.analytics.features import compute_features_as_of
from app.data_ingestion.connectors import load_orders_dataframe
from app.database.models import ChurnLabel, Customer, Order, RFMScore
from app.database.session import get_db
from app.ml.predictor import try_load_model
from app.ml.shap_explainer import explain_customer
from app.recommendations.engine import generate_recommendations

router = APIRouter(tags=["Customers"])


def _build_customer_query(
    db: Session,
    search: Optional[str] = None,
    segment: Optional[str] = None,
    risk_category: Optional[str] = None,
    channel: Optional[str] = None,
):
    query = (
        db.query(Customer, RFMScore, ChurnLabel)
        .outerjoin(RFMScore, Customer.customer_id == RFMScore.customer_id)
        .outerjoin(ChurnLabel, Customer.customer_id == ChurnLabel.customer_id)
    )
    if search:
        like = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Customer.customer_id.ilike(like),
                Customer.location.ilike(like),
                Customer.preferred_category.ilike(like),
                RFMScore.segment.ilike(like),
            )
        )
    if segment and segment != "All":
        query = query.filter(RFMScore.segment == segment)
    if risk_category and risk_category != "All":
        query = query.filter(ChurnLabel.risk_category == risk_category)
    if channel and channel != "All":
        query = query.filter(Customer.acquisition_channel == channel)
    return query


def _serialize_row(c: Customer, rfm: Optional[RFMScore], ch: Optional[ChurnLabel]) -> dict:
    return {
        "customer_id": c.customer_id,
        "location": c.location,
        "acquisition_channel": c.acquisition_channel,
        "preferred_category": c.preferred_category,
        "recency": rfm.recency if rfm else 0,
        "frequency": rfm.frequency if rfm else c.total_orders,
        "monetary": round(rfm.monetary if rfm else c.total_spent, 2),
        "r_score": rfm.r_score if rfm else 0,
        "f_score": rfm.f_score if rfm else 0,
        "m_score": rfm.m_score if rfm else 0,
        "rfm_code": rfm.rfm_code if rfm else "000",
        "segment": rfm.segment if rfm else "Unscored",
        "churn_probability": round(ch.churn_probability if ch else 0.0, 4),
        "risk_category": ch.risk_category if ch else "Low",
        "clv_estimate": round(ch.clv_estimate if ch else c.total_spent * 0.58, 2),
        "revenue_at_risk": round(ch.revenue_at_risk if ch else 0.0, 2),
        "avg_order_value": round(c.avg_order_value, 2),
        "satisfaction_score": round(c.satisfaction_score, 2),
        "support_tickets": c.support_tickets,
        "last_order_date": c.last_order_date.isoformat() if c.last_order_date else None,
    }


@router.get("/customers")
def list_customers(
    search: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    channel: Optional[str] = Query(default=None),
    sort_by: str = Query(default="churn_probability"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
):
    query = _build_customer_query(db, search, segment, risk_category, channel)

    sort_map = {
        "customer_id": Customer.customer_id,
        "recency": RFMScore.recency,
        "frequency": RFMScore.frequency,
        "monetary": RFMScore.monetary,
        "rfm_total": RFMScore.rfm_total,
        "segment": RFMScore.segment,
        "churn_probability": ChurnLabel.churn_probability,
        "risk_category": ChurnLabel.risk_category,
        "clv_estimate": ChurnLabel.clv_estimate,
        "revenue_at_risk": ChurnLabel.revenue_at_risk,
    }
    col = sort_map.get(sort_by, ChurnLabel.churn_probability)
    order_expr = desc(col) if sort_dir.lower() == "desc" else asc(col)

    total = query.count()
    total_pages = max(1, math.ceil(total / page_size))
    offset = (page - 1) * page_size
    rows = query.order_by(order_expr, asc(Customer.customer_id)).offset(offset).limit(page_size).all()

    return {
        "items": [_serialize_row(c, rfm, ch) for c, rfm, ch in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
    }


@router.get("/customers/export")
def export_customers_csv(
    search: Optional[str] = Query(default=None),
    segment: Optional[str] = Query(default=None),
    risk_category: Optional[str] = Query(default=None),
    channel: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = _build_customer_query(db, search, segment, risk_category, channel)
    rows = query.order_by(desc(ChurnLabel.revenue_at_risk)).limit(10000).all()

    output = io.StringIO()
    fieldnames = [
        "customer_id", "segment", "rfm_code", "recency", "frequency", "monetary",
        "churn_probability", "risk_category", "clv_estimate", "revenue_at_risk",
        "avg_order_value", "acquisition_channel", "preferred_category",
        "location", "satisfaction_score", "support_tickets", "last_order_date",
    ]
    writer = csv.DictWriter(output, fieldnames=fieldnames)
    writer.writeheader()
    for c, rfm, ch in rows:
        item = _serialize_row(c, rfm, ch)
        writer.writerow({k: item.get(k, "") for k in fieldnames})

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="retainiq_customers.csv"'},
    )


@router.get("/customers/{customer_id}")
def get_customer_detail(customer_id: str, db: Session = Depends(get_db)):
    row = (
        db.query(Customer, RFMScore, ChurnLabel)
        .outerjoin(RFMScore, Customer.customer_id == RFMScore.customer_id)
        .outerjoin(ChurnLabel, Customer.customer_id == ChurnLabel.customer_id)
        .filter(Customer.customer_id == customer_id)
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found.")

    c, rfm, ch = row
    summary = _serialize_row(c, rfm, ch)

    # Recent orders
    recent_orders_rows = (
        db.query(Order)
        .filter(Order.customer_id == customer_id)
        .order_by(Order.order_date.desc())
        .limit(25)
        .all()
    )
    orders_list = [
        {
            "order_id": o.order_id,
            "order_date": o.order_date.isoformat(),
            "amount": round(o.amount, 2),
            "quantity": o.quantity,
            "discount_pct": o.discount_pct,
            "product_category": o.product_category,
            "payment_method": o.payment_method,
            "returned": o.returned,
        }
        for o in recent_orders_rows
    ]

    # SHAP / attribution explanation
    explanation = None
    model, metadata = try_load_model()
    if model is not None and metadata is not None and recent_orders_rows:
        # Build features strictly from this customer's orders
        orders_df = pd.DataFrame([
            {
                "order_id": o.order_id,
                "customer_id": o.customer_id,
                "order_date": pd.Timestamp(o.order_date),
                "amount": o.amount,
                "discount_pct": o.discount_pct,
                "product_category": o.product_category or "General",
                "returned": int(o.returned),
                "signup_date": pd.Timestamp(c.signup_date or o.order_date),
                "support_tickets": c.support_tickets,
                "satisfaction_score": c.satisfaction_score,
                "email_opt_in": int(c.email_opt_in),
            }
            for o in db.query(Order).filter(Order.customer_id == customer_id).all()
        ])
        global_max = db.query(Order.order_date).order_by(Order.order_date.desc()).first()
        as_of = pd.Timestamp(global_max[0]) if global_max else orders_df["order_date"].max()
        feat_df = compute_features_as_of(orders_df, as_of)
        if not feat_df.empty:
            feat_dict = feat_df.iloc[0].to_dict()
            explanation = explain_customer(model, metadata, feat_dict, top_k=3)

    # Tailored retention recommendations
    recs = generate_recommendations(
        summary["risk_category"],
        summary["segment"],
        {
            "recency": summary["recency"],
            "monetary": summary["monetary"],
            "support_tickets": c.support_tickets,
            "satisfaction_score": c.satisfaction_score,
            "return_rate": c.return_rate,
            "avg_discount_pct": c.avg_discount_pct,
            "email_opt_in": c.email_opt_in,
        },
    )

    return {
        "customer": summary,
        "profile": {
            "signup_date": c.signup_date.isoformat() if c.signup_date else None,
            "first_order_date": c.first_order_date.isoformat() if c.first_order_date else None,
            "preferred_payment": c.preferred_payment,
            "avg_discount_pct": round(c.avg_discount_pct, 2),
            "return_rate": round(c.return_rate * 100.0, 1),
            "email_opt_in": c.email_opt_in,
        },
        "orders": orders_list,
        "explanation": explanation,
        "recommendations": recs,
    }

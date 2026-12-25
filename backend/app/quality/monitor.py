"""Data quality profiling and monitoring over persisted database tables."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.models import ChurnLabel, Customer, IngestionLog, Order, RFMScore


def get_data_quality_report(db: Session) -> Dict[str, Any]:
    """Compute real-time data quality metrics directly from DB and ingestion logs."""
    total_customers = db.query(func.count(Customer.id)).scalar() or 0
    total_orders = db.query(func.count(Order.id)).scalar() or 0
    rfm_count = db.query(func.count(RFMScore.id)).scalar() or 0
    scored_count = db.query(func.count(ChurnLabel.id)).scalar() or 0

    invalid_amounts = db.query(func.count(Order.id)).filter(Order.amount <= 0).scalar() or 0
    null_cust_locations = db.query(func.count(Customer.id)).filter(Customer.location.is_(None)).scalar() or 0
    null_cust_channels = db.query(func.count(Customer.id)).filter(Customer.acquisition_channel.is_(None)).scalar() or 0
    null_categories = db.query(func.count(Order.id)).filter(Order.product_category.is_(None)).scalar() or 0

    min_date = db.query(func.min(Order.order_date)).scalar()
    max_date = db.query(func.max(Order.order_date)).scalar()

    # Check duplicate order_ids (should be 0 due to unique constraint)
    dup_orders = (
        db.query(Order.order_id, func.count(Order.id))
        .group_by(Order.order_id)
        .having(func.count(Order.id) > 1)
        .count()
    )

    recent_logs_rows = (
        db.query(IngestionLog)
        .order_by(IngestionLog.created_at.desc())
        .limit(10)
        .all()
    )
    total_duplicates_filtered = sum(l.duplicate_rows for l in recent_logs_rows)
    total_invalid_filtered = sum(l.invalid_rows for l in recent_logs_rows)
    last_sync = recent_logs_rows[0].created_at.isoformat() if recent_logs_rows else None

    null_rates = {
        "customer_location": round(null_cust_locations / max(total_customers, 1) * 100.0, 2),
        "acquisition_channel": round(null_cust_channels / max(total_customers, 1) * 100.0, 2),
        "product_category": round(null_categories / max(total_orders, 1) * 100.0, 2),
        "order_amount_invalid": round(invalid_amounts / max(total_orders, 1) * 100.0, 2),
    }

    # Composite quality score 0-100
    penalties = (
        sum(null_rates.values()) * 1.5
        + (dup_orders * 5.0)
        + (0 if rfm_count == total_customers else 10.0)
        + (0 if scored_count == total_customers else 10.0)
    )
    quality_score = round(max(0.0, min(100.0, 100.0 - penalties)), 1)

    status = "healthy"
    if total_orders == 0:
        status = "empty"
    elif quality_score < 80:
        status = "warning"

    logs: List[Dict[str, Any]] = []
    for l in recent_logs_rows:
        logs.append({
            "id": l.id,
            "source_name": l.source_name,
            "source_type": l.source_type,
            "status": l.status,
            "total_rows": l.total_rows,
            "accepted_rows": l.accepted_rows,
            "duplicate_rows": l.duplicate_rows,
            "invalid_rows": l.invalid_rows,
            "warnings": json.loads(l.warnings_json) if l.warnings_json else [],
            "error_message": l.error_message,
            "created_at": l.created_at.isoformat(),
        })

    return {
        "status": status,
        "quality_score": quality_score,
        "total_records": total_orders,
        "total_customers": total_customers,
        "rfm_scored_customers": rfm_count,
        "churn_scored_customers": scored_count,
        "duplicate_records": dup_orders,
        "duplicates_filtered_on_ingest": total_duplicates_filtered,
        "invalid_records": invalid_amounts,
        "invalid_filtered_on_ingest": total_invalid_filtered,
        "null_rates": null_rates,
        "date_range": {
            "start": min_date.isoformat() if min_date else None,
            "end": max_date.isoformat() if max_date else None,
        },
        "last_sync": last_sync,
        "ingestion_logs": logs,
    }

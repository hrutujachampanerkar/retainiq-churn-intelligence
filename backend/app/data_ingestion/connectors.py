"""Data connectors (CSV, Excel, Parquet, and optional BigQuery) + DB loader."""

from __future__ import annotations

import io
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Tuple

import pandas as pd
from sqlalchemy.orm import Session

from app.core.config import settings
from app.data_ingestion.validator import ValidationResult, validate_and_clean_transactions
from app.database.models import Customer, IngestionLog, Order


def read_dataframe_from_bytes(filename: str, content: bytes) -> pd.DataFrame:
    """Read CSV, Excel (.xlsx/.xls), or Parquet bytes into a DataFrame."""
    ext = Path(filename).suffix.lower()
    buffer = io.BytesIO(content)
    if ext == ".csv":
        return pd.read_csv(buffer)
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(buffer)
    if ext == ".parquet":
        return pd.read_parquet(buffer)
    raise ValueError(f"Unsupported file format '{ext}'. Please upload CSV, Excel (.xlsx/.xls), or Parquet.")


def read_dataframe_from_path(path: Path) -> pd.DataFrame:
    """Read CSV, Excel, or Parquet from local path."""
    ext = path.suffix.lower()
    if ext == ".parquet":
        return pd.read_parquet(path)
    if ext == ".csv":
        return pd.read_csv(path)
    if ext in (".xlsx", ".xls"):
        return pd.read_excel(path)
    raise ValueError(f"Unsupported file format '{ext}'.")


def load_from_bigquery_stub() -> Dict[str, Any]:
    """Return BigQuery connector status/configuration instructions."""
    configured = bool(settings.BIGQUERY_PROJECT_ID and settings.BIGQUERY_DATASET and settings.BIGQUERY_TABLE)
    return {
        "configured": configured,
        "project_id": settings.BIGQUERY_PROJECT_ID or None,
        "dataset": settings.BIGQUERY_DATASET or None,
        "table": settings.BIGQUERY_TABLE or None,
        "note": (
            "Set BIGQUERY_PROJECT_ID, BIGQUERY_DATASET, BIGQUERY_TABLE, and GOOGLE_APPLICATION_CREDENTIALS "
            "in .env to enable direct BigQuery warehouse sync."
        ),
    }


def upsert_transactions_to_db(
    db: Session,
    cleaned_df: pd.DataFrame,
    replace_existing: bool = False,
) -> Tuple[int, int]:
    """Persist validated customers and orders efficiently using bulk operations."""
    if replace_existing:
        db.query(Order).delete()
        db.query(Customer).delete()
        db.commit()

    # Build customer aggregates from cleaned orders
    def _mode_or_first(s: pd.Series) -> str:
        m = s.mode()
        return str(m.iloc[0]) if len(m) > 0 else "Unknown"

    cust_agg = cleaned_df.groupby("customer_id", as_index=False).agg(
        location=("location", "last"),
        acquisition_channel=("acquisition_channel", "first"),
        signup_date=("signup_date", "min"),
        preferred_category=("product_category", _mode_or_first),
        preferred_payment=("payment_method", _mode_or_first),
        support_tickets=("support_tickets", "max"),
        satisfaction_score=("satisfaction_score", "mean"),
        email_opt_in=("email_opt_in", "last"),
        total_orders=("order_id", "nunique"),
        total_spent=("amount", "sum"),
        avg_order_value=("amount", "mean"),
        avg_discount_pct=("discount_pct", "mean"),
        return_rate=("returned", "mean"),
        first_order_date=("order_date", "min"),
        last_order_date=("order_date", "max"),
    )

    now = datetime.now(timezone.utc)
    existing_cust_ids = {
        row[0] for row in db.query(Customer.customer_id).all()
    }
    existing_order_ids = set()
    if not replace_existing:
        existing_order_ids = {row[0] for row in db.query(Order.order_id).all()}

    new_customers = []
    for rec in cust_agg.to_dict(orient="records"):
        cid = str(rec["customer_id"])
        if cid in existing_cust_ids:
            continue
        new_customers.append({
            "customer_id": cid,
            "location": rec["location"],
            "acquisition_channel": rec["acquisition_channel"],
            "signup_date": rec["signup_date"],
            "preferred_category": rec["preferred_category"],
            "preferred_payment": rec["preferred_payment"],
            "support_tickets": int(rec["support_tickets"]),
            "satisfaction_score": round(float(rec["satisfaction_score"]), 2),
            "email_opt_in": bool(rec["email_opt_in"]),
            "total_orders": int(rec["total_orders"]),
            "total_spent": round(float(rec["total_spent"]), 2),
            "avg_order_value": round(float(rec["avg_order_value"]), 2),
            "avg_discount_pct": round(float(rec["avg_discount_pct"]), 2),
            "return_rate": round(float(rec["return_rate"]), 4),
            "first_order_date": rec["first_order_date"],
            "last_order_date": rec["last_order_date"],
            "created_at": now,
            "updated_at": now,
        })

    if new_customers:
        db.bulk_insert_mappings(Customer, new_customers)
        db.flush()

    order_rows = []
    for rec in cleaned_df.to_dict(orient="records"):
        oid = str(rec["order_id"])
        if oid in existing_order_ids:
            continue
        order_rows.append({
            "order_id": oid,
            "customer_id": str(rec["customer_id"]),
            "order_date": rec["order_date"],
            "amount": round(float(rec["amount"]), 2),
            "quantity": int(rec["quantity"]),
            "discount_pct": round(float(rec["discount_pct"]), 2),
            "product_category": str(rec["product_category"]),
            "payment_method": str(rec["payment_method"]),
            "location": str(rec["location"]),
            "returned": bool(rec["returned"]),
            "created_at": now,
        })

    if order_rows:
        chunk_size = 5000
        for i in range(0, len(order_rows), chunk_size):
            db.bulk_insert_mappings(Order, order_rows[i : i + chunk_size])

    db.commit()

    # If appending onto existing customers, refresh aggregates for touched customers
    if not replace_existing and len(existing_cust_ids) > 0:
        refresh_customer_aggregates(db)

    return len(new_customers), len(order_rows)


def refresh_customer_aggregates(db: Session) -> None:
    """Recompute customer rollup columns from persisted orders."""
    orders_df = load_orders_dataframe(db)
    if orders_df.empty:
        return

    def _mode_or_first(s: pd.Series) -> str:
        m = s.mode()
        return str(m.iloc[0]) if len(m) > 0 else "Unknown"

    agg = orders_df.groupby("customer_id", as_index=False).agg(
        total_orders=("order_id", "nunique"),
        total_spent=("amount", "sum"),
        avg_order_value=("amount", "mean"),
        avg_discount_pct=("discount_pct", "mean"),
        return_rate=("returned", "mean"),
        first_order_date=("order_date", "min"),
        last_order_date=("order_date", "max"),
        preferred_category=("product_category", _mode_or_first),
        preferred_payment=("payment_method", _mode_or_first),
    )

    cust_map = {c.customer_id: c for c in db.query(Customer).all()}
    for rec in agg.to_dict(orient="records"):
        c = cust_map.get(rec["customer_id"])
        if not c:
            continue
        c.total_orders = int(rec["total_orders"])
        c.total_spent = round(float(rec["total_spent"]), 2)
        c.avg_order_value = round(float(rec["avg_order_value"]), 2)
        c.avg_discount_pct = round(float(rec["avg_discount_pct"]), 2)
        c.return_rate = round(float(rec["return_rate"]), 4)
        c.first_order_date = rec["first_order_date"]
        c.last_order_date = rec["last_order_date"]
        c.preferred_category = rec["preferred_category"]
        c.preferred_payment = rec["preferred_payment"]
    db.commit()


def load_orders_dataframe(db: Session) -> pd.DataFrame:
    """Load orders + customer attributes into a pandas DataFrame for analytics/ML."""
    rows = (
        db.query(
            Order.order_id,
            Order.customer_id,
            Order.order_date,
            Order.amount,
            Order.quantity,
            Order.discount_pct,
            Order.product_category,
            Order.payment_method,
            Order.location,
            Order.returned,
            Customer.signup_date,
            Customer.acquisition_channel,
            Customer.support_tickets,
            Customer.satisfaction_score,
            Customer.email_opt_in,
        )
        .join(Customer, Order.customer_id == Customer.customer_id)
        .all()
    )
    if not rows:
        return pd.DataFrame()
    df = pd.DataFrame(
        rows,
        columns=[
            "order_id", "customer_id", "order_date", "amount", "quantity",
            "discount_pct", "product_category", "payment_method", "location",
            "returned", "signup_date", "acquisition_channel", "support_tickets",
            "satisfaction_score", "email_opt_in",
        ],
    )
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["signup_date"] = pd.to_datetime(df["signup_date"])
    return df


def record_ingestion_log(
    db: Session,
    source_name: str,
    source_type: str,
    validation: ValidationResult,
    status: str = "success",
    error_message: str | None = None,
) -> IngestionLog:
    log = IngestionLog(
        source_name=source_name,
        source_type=source_type,
        status=status,
        total_rows=validation.total_rows,
        accepted_rows=validation.accepted_rows,
        duplicate_rows=validation.duplicate_rows,
        invalid_rows=validation.invalid_rows,
        null_rates_json=json.dumps(validation.null_rates),
        warnings_json=json.dumps(validation.warnings),
        error_message=error_message,
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


def ingest_dataframe(
    db: Session,
    raw_df: pd.DataFrame,
    source_name: str,
    source_type: str = "csv",
    replace_existing: bool = False,
) -> Dict[str, Any]:
    """Validate, persist, and log an incoming dataset."""
    validation = validate_and_clean_transactions(raw_df)
    if not validation.is_valid:
        record_ingestion_log(
            db, source_name, source_type, validation,
            status="failed", error_message="; ".join(validation.errors),
        )
        return {
            "status": "failed",
            "errors": validation.errors,
            "warnings": validation.warnings,
            "column_mapping": validation.column_mapping,
            "total_rows": validation.total_rows,
            "accepted_rows": 0,
            "duplicate_rows": validation.duplicate_rows,
            "invalid_rows": validation.invalid_rows,
            "null_rates": validation.null_rates,
        }

    new_customers, new_orders = upsert_transactions_to_db(
        db, validation.cleaned_df, replace_existing=replace_existing
    )
    record_ingestion_log(db, source_name, source_type, validation, status="success")
    return {
        "status": "success",
        "source_name": source_name,
        "new_customers": new_customers,
        "new_orders": new_orders,
        "total_rows": validation.total_rows,
        "accepted_rows": validation.accepted_rows,
        "duplicate_rows": validation.duplicate_rows,
        "invalid_rows": validation.invalid_rows,
        "column_mapping": validation.column_mapping,
        "null_rates": validation.null_rates,
        "warnings": validation.warnings,
        "errors": [],
    }

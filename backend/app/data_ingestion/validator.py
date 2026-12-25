"""Schema auto-detection, validation, cleaning, and deduplication for uploaded data."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

import numpy as np
import pandas as pd


COLUMN_ALIASES: Dict[str, List[str]] = {
    "customer_id": ["customer_id", "customerid", "cust_id", "client_id", "user_id", "member_id", "account_id", "customer"],
    "order_id": ["order_id", "orderid", "invoice_id", "invoice", "transaction_id", "txn_id", "tx_id", "receipt_id"],
    "order_date": ["order_date", "orderdate", "date", "purchase_date", "transaction_date", "txn_date", "created_at", "invoice_date"],
    "amount": ["amount", "total", "total_amount", "order_value", "revenue", "price", "sales", "spend", "net_amount", "gross_amount"],
    "quantity": ["quantity", "qty", "units", "items", "count"],
    "discount_pct": ["discount_pct", "discount", "discount_percent", "promo_discount"],
    "product_category": ["product_category", "category", "product_type", "department", "item_category"],
    "payment_method": ["payment_method", "payment", "payment_type", "pay_method"],
    "location": ["location", "city", "region", "country", "geo", "market"],
    "acquisition_channel": ["acquisition_channel", "channel", "source", "marketing_channel", "utm_source"],
    "signup_date": ["signup_date", "registration_date", "joined_at", "join_date", "created_date"],
    "support_tickets": ["support_tickets", "tickets", "num_tickets", "support_cases"],
    "satisfaction_score": ["satisfaction_score", "csat", "rating", "nps_proxy", "satisfaction"],
    "email_opt_in": ["email_opt_in", "opt_in", "subscribed", "marketing_opt_in"],
    "returned": ["returned", "is_returned", "refunded", "return_flag"],
}

REQUIRED_COLUMNS = ["customer_id", "order_date", "amount"]


@dataclass
class ValidationResult:
    cleaned_df: pd.DataFrame
    total_rows: int
    accepted_rows: int
    duplicate_rows: int
    invalid_rows: int
    column_mapping: Dict[str, str]
    null_rates: Dict[str, float]
    warnings: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)

    @property
    def is_valid(self) -> bool:
        return len(self.errors) == 0 and self.accepted_rows > 0


def _normalize_col_name(col: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(col).strip().lower()).strip("_")


def detect_column_mapping(df: pd.DataFrame) -> Dict[str, str]:
    """Auto-detect source-to-canonical column mapping."""
    normalized = {_normalize_col_name(c): c for c in df.columns}
    mapping: Dict[str, str] = {}
    used_sources = set()

    for canonical, aliases in COLUMN_ALIASES.items():
        for alias in aliases:
            if alias in normalized and normalized[alias] not in used_sources:
                mapping[canonical] = normalized[alias]
                used_sources.add(normalized[alias])
                break
    return mapping


def _make_order_id(row_idx: int, customer_id: str, order_date: str, amount: float) -> str:
    raw = f"{customer_id}|{order_date}|{amount:.2f}|{row_idx}"
    digest = hashlib.md5(raw.encode("utf-8")).hexdigest()[:10].upper()
    return f"ORD-IMP-{digest}"


def validate_and_clean_transactions(raw_df: pd.DataFrame) -> ValidationResult:
    """Validate, clean, normalize, and deduplicate transaction rows."""
    warnings: List[str] = []
    errors: List[str] = []
    total_rows = len(raw_df)

    if total_rows == 0:
        return ValidationResult(
            cleaned_df=pd.DataFrame(),
            total_rows=0,
            accepted_rows=0,
            duplicate_rows=0,
            invalid_rows=0,
            column_mapping={},
            null_rates={},
            errors=["Uploaded file contains no rows."],
        )

    mapping = detect_column_mapping(raw_df)
    missing_required = [c for c in REQUIRED_COLUMNS if c not in mapping]
    if missing_required:
        errors.append(
            f"Missing required column(s): {', '.join(missing_required)}. "
            f"Detected columns: {', '.join(map(str, raw_df.columns.tolist()[:15]))}."
        )
        return ValidationResult(
            cleaned_df=pd.DataFrame(),
            total_rows=total_rows,
            accepted_rows=0,
            duplicate_rows=0,
            invalid_rows=total_rows,
            column_mapping=mapping,
            null_rates={},
            errors=errors,
        )

    df = pd.DataFrame()
    for canonical, src_col in mapping.items():
        df[canonical] = raw_df[src_col]

    # Compute raw null rates before dropping bad rows
    null_rates = {
        col: round(float(df[col].isna().mean() * 100.0), 2)
        for col in df.columns
    }

    # Normalize customer_id
    df["customer_id"] = df["customer_id"].astype("string").str.strip()
    bad_cust = df["customer_id"].isna() | (df["customer_id"] == "") | (df["customer_id"].str.lower().isin(["nan", "none", "null"]))
    n_bad_cust = int(bad_cust.sum())
    if n_bad_cust:
        warnings.append(f"Dropped {n_bad_cust} row(s) with missing or empty customer_id.")

    # Parse order_date safely
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce", format="mixed")
    bad_date = df["order_date"].isna()
    n_bad_date = int(bad_date.sum())
    if n_bad_date:
        warnings.append(f"Dropped {n_bad_date} row(s) with unparseable order_date.")

    # Clean currency symbols & validate positive numeric amount
    amt_str = (
        df["amount"]
        .astype("string")
        .str.replace(r"[$,£€₹\s,]", "", regex=True)
    )
    df["amount"] = pd.to_numeric(amt_str, errors="coerce")
    bad_amt = df["amount"].isna() | (df["amount"] <= 0) | (~np.isfinite(df["amount"].fillna(-1)))
    n_bad_amt = int(bad_amt.sum())
    if n_bad_amt:
        warnings.append(f"Dropped {n_bad_amt} row(s) with null, non-numeric, or non-positive amount.")

    invalid_mask = bad_cust | bad_date | bad_amt
    invalid_rows = int(invalid_mask.sum())
    df = df.loc[~invalid_mask].copy()

    if len(df) == 0:
        errors.append("No valid transaction rows remained after validation.")
        return ValidationResult(
            cleaned_df=pd.DataFrame(),
            total_rows=total_rows,
            accepted_rows=0,
            duplicate_rows=0,
            invalid_rows=invalid_rows,
            column_mapping=mapping,
            null_rates=null_rates,
            warnings=warnings,
            errors=errors,
        )

    # Order ID generation or cleanup
    if "order_id" in df.columns:
        df["order_id"] = df["order_id"].astype("string").str.strip()
        missing_oid = df["order_id"].isna() | (df["order_id"] == "")
        if missing_oid.any():
            df.loc[missing_oid, "order_id"] = [
                _make_order_id(idx, str(cid), dt.strftime("%Y-%m-%d"), float(amt))
                for idx, cid, dt, amt in zip(
                    df.index[missing_oid],
                    df.loc[missing_oid, "customer_id"],
                    df.loc[missing_oid, "order_date"],
                    df.loc[missing_oid, "amount"],
                )
            ]
    else:
        df["order_id"] = [
            _make_order_id(idx, str(cid), dt.strftime("%Y-%m-%d"), float(amt))
            for idx, cid, dt, amt in zip(df.index, df["customer_id"], df["order_date"], df["amount"])
        ]
        warnings.append("No order_id column detected; generated deterministic synthetic IDs.")

    # Deduplicate by order_id (and fallback customer_id + order_date + amount)
    before_dedup = len(df)
    df = df.drop_duplicates(subset=["order_id"], keep="first")
    duplicate_rows = before_dedup - len(df)
    if duplicate_rows:
        warnings.append(f"Removed {duplicate_rows} duplicate order_id row(s).")

    # Fill optional attributes with clean defaults
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce").fillna(1).clip(lower=1).astype(int) if "quantity" in df.columns else 1
    df["discount_pct"] = pd.to_numeric(df["discount_pct"], errors="coerce").fillna(0.0).clip(0, 95).round(2) if "discount_pct" in df.columns else 0.0
    df["product_category"] = df["product_category"].fillna("General").astype(str).str.strip() if "product_category" in df.columns else "General"
    df["payment_method"] = df["payment_method"].fillna("Card").astype(str).str.strip() if "payment_method" in df.columns else "Card"
    df["location"] = df["location"].fillna("Unknown").astype(str).str.strip() if "location" in df.columns else "Unknown"
    df["acquisition_channel"] = df["acquisition_channel"].fillna("Direct").astype(str).str.strip() if "acquisition_channel" in df.columns else "Direct"

    if "signup_date" in df.columns:
        df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce", format="mixed")
        df["signup_date"] = df["signup_date"].fillna(df["order_date"])
    else:
        first_dates = df.groupby("customer_id")["order_date"].transform("min")
        df["signup_date"] = first_dates

    df["support_tickets"] = pd.to_numeric(df["support_tickets"], errors="coerce").fillna(0).clip(lower=0).astype(int) if "support_tickets" in df.columns else 0
    df["satisfaction_score"] = pd.to_numeric(df["satisfaction_score"], errors="coerce").fillna(3.8).clip(1.0, 5.0).round(2) if "satisfaction_score" in df.columns else 3.8
    df["email_opt_in"] = pd.to_numeric(df["email_opt_in"], errors="coerce").fillna(1).astype(bool) if "email_opt_in" in df.columns else True
    df["returned"] = pd.to_numeric(df["returned"], errors="coerce").fillna(0).astype(bool) if "returned" in df.columns else False

    df["amount"] = df["amount"].round(2)
    df["order_date"] = df["order_date"].dt.date
    df["signup_date"] = df["signup_date"].dt.date

    return ValidationResult(
        cleaned_df=df.reset_index(drop=True),
        total_rows=total_rows,
        accepted_rows=len(df),
        duplicate_rows=duplicate_rows,
        invalid_rows=invalid_rows,
        column_mapping=mapping,
        null_rates=null_rates,
        warnings=warnings,
        errors=errors,
    )

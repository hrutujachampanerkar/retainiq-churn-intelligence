"""Leakage-free temporal feature engineering for customer churn prediction.

Training features are strictly computed from transactions on or before
`observation_date = max_date - horizon_days`. The binary churn label `is_churned`
checks whether the customer failed to purchase during the subsequent window
`(observation_date, observation_date + horizon_days]`.
"""

from __future__ import annotations

from typing import List, Tuple

import numpy as np
import pandas as pd


FEATURE_COLUMNS: List[str] = [
    "recency",
    "frequency",
    "monetary",
    "avg_order_value",
    "tenure_days",
    "avg_gap_days",
    "gap_trend_ratio",
    "orders_last_90d",
    "spend_last_90d",
    "avg_discount_pct",
    "return_rate",
    "support_tickets",
    "satisfaction_score",
    "email_opt_in",
    "category_diversity",
]

FEATURE_LABELS = {
    "recency": "Days Since Last Order",
    "frequency": "Total Orders",
    "monetary": "Lifetime Spend ($)",
    "avg_order_value": "Average Order Value ($)",
    "tenure_days": "Customer Tenure (Days)",
    "avg_gap_days": "Avg Days Between Orders",
    "gap_trend_ratio": "Recency / Avg Cadence Ratio",
    "orders_last_90d": "Orders (Last 90 Days)",
    "spend_last_90d": "Spend (Last 90 Days)",
    "avg_discount_pct": "Avg Discount Used (%)",
    "return_rate": "Order Return Rate",
    "support_tickets": "Support Tickets",
    "satisfaction_score": "CSAT Score (1-5)",
    "email_opt_in": "Email Opt-In",
    "category_diversity": "Unique Categories Bought",
}


def compute_features_as_of(orders_df: pd.DataFrame, as_of_date: pd.Timestamp) -> pd.DataFrame:
    """Compute customer behavioral features strictly using orders <= as_of_date."""
    as_of = pd.Timestamp(as_of_date)
    hist = orders_df.loc[orders_df["order_date"] <= as_of].copy()
    if hist.empty:
        return pd.DataFrame(columns=["customer_id"] + FEATURE_COLUMNS)

    hist = hist.sort_values(["customer_id", "order_date"])
    hist["prev_date"] = hist.groupby("customer_id")["order_date"].shift(1)
    hist["gap_days"] = (hist["order_date"] - hist["prev_date"]).dt.days

    window_90_start = as_of - pd.Timedelta(days=90)
    recent_90 = hist.loc[hist["order_date"] > window_90_start]
    r90_agg = recent_90.groupby("customer_id", as_index=False).agg(
        orders_last_90d=("order_id", "nunique"),
        spend_last_90d=("amount", "sum"),
    )

    agg = hist.groupby("customer_id", as_index=False).agg(
        first_order=("order_date", "min"),
        last_order=("order_date", "max"),
        frequency=("order_id", "nunique"),
        monetary=("amount", "sum"),
        avg_order_value=("amount", "mean"),
        avg_gap_days=("gap_days", "mean"),
        avg_discount_pct=("discount_pct", "mean"),
        return_rate=("returned", "mean"),
        support_tickets=("support_tickets", "max"),
        satisfaction_score=("satisfaction_score", "mean"),
        email_opt_in=("email_opt_in", "last"),
        category_diversity=("product_category", "nunique"),
        signup_date=("signup_date", "min"),
    )

    agg = agg.merge(r90_agg, on="customer_id", how="left")
    agg["orders_last_90d"] = agg["orders_last_90d"].fillna(0).astype(float)
    agg["spend_last_90d"] = agg["spend_last_90d"].fillna(0.0).astype(float)

    agg["recency"] = (as_of - agg["last_order"]).dt.days.clip(lower=0).astype(float)
    agg["tenure_days"] = (as_of - agg["first_order"]).dt.days.clip(lower=1).astype(float)

    # For single-order customers estimate avg_gap from tenure
    median_gap = float(agg["avg_gap_days"].dropna().median()) if agg["avg_gap_days"].notna().any() else 45.0
    agg["avg_gap_days"] = agg["avg_gap_days"].fillna(np.maximum(agg["tenure_days"], median_gap)).clip(lower=1.0)
    agg["gap_trend_ratio"] = (agg["recency"] / agg["avg_gap_days"]).clip(0.0, 20.0)

    agg["email_opt_in"] = agg["email_opt_in"].astype(float)
    agg["monetary"] = agg["monetary"].round(2)
    agg["avg_order_value"] = agg["avg_order_value"].round(2)
    agg["spend_last_90d"] = agg["spend_last_90d"].round(2)
    agg["avg_gap_days"] = agg["avg_gap_days"].round(2)
    agg["gap_trend_ratio"] = agg["gap_trend_ratio"].round(3)
    agg["return_rate"] = agg["return_rate"].fillna(0.0).round(4)
    agg["avg_discount_pct"] = agg["avg_discount_pct"].fillna(0.0).round(2)
    agg["support_tickets"] = agg["support_tickets"].fillna(0).astype(float)
    agg["satisfaction_score"] = agg["satisfaction_score"].fillna(3.8).round(2)
    agg["category_diversity"] = agg["category_diversity"].fillna(1).astype(float)

    return agg[["customer_id"] + FEATURE_COLUMNS].reset_index(drop=True)


def build_training_dataset(
    orders_df: pd.DataFrame,
    horizon_days: int = 90,
) -> Tuple[pd.DataFrame, pd.Timestamp]:
    """Build leakage-free labeled training dataset using a temporal cutoff.

    Returns (features_with_target_df, observation_date).
    """
    work = orders_df.copy()
    work["order_date"] = pd.to_datetime(work["order_date"])
    max_date = work["order_date"].max()
    min_date = work["order_date"].min()

    total_span = (max_date - min_date).days
    effective_horizon = horizon_days if total_span > horizon_days + 30 else max(14, total_span // 3)
    observation_date = max_date - pd.Timedelta(days=effective_horizon)

    features = compute_features_as_of(work, observation_date)
    if features.empty:
        return pd.DataFrame(), observation_date

    future_df = work.loc[
        (work["order_date"] > observation_date)
        & (work["order_date"] <= observation_date + pd.Timedelta(days=effective_horizon))
    ]
    active_in_future = set(future_df["customer_id"].unique())

    features["is_churned"] = (~features["customer_id"].isin(active_in_future)).astype(int)
    features["horizon_days"] = effective_horizon
    return features, observation_date


def estimate_clv(df_features: pd.DataFrame, horizon_months: int = 12) -> pd.Series:
    """Simple transparent CLV estimate: annualized expected value * gross margin proxy (0.58)."""
    tenure_months = np.maximum(df_features["tenure_days"] / 30.0, 1.0)
    monthly_orders = df_features["frequency"] / tenure_months
    # Dampen runaway extrapolation for very new high-frequency accounts
    monthly_orders = np.clip(monthly_orders, 0.05, 4.0)
    gross_margin = 0.58
    clv = monthly_orders * df_features["avg_order_value"] * horizon_months * gross_margin
    return np.round(np.maximum(clv, df_features["avg_order_value"] * 0.5), 2)

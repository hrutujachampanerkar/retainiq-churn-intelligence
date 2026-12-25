"""Unit tests verifying leakage-free churn labeling, ML training, risk tiers, and ROI math."""

from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.analytics.features import build_training_dataset, compute_features_as_of
from app.ml.predictor import assign_risk_category
from app.recommendations.engine import simulate_financial_impact
from data.sample_generator import generate_dataset


def test_no_future_data_leakage_in_features():
    df = generate_dataset(n_customers=300, months=18, seed=7)
    labeled, obs_date = build_training_dataset(df, horizon_days=90)
    assert not labeled.empty
    assert labeled["is_churned"].nunique() == 2

    # Mutate future orders drastically and confirm features at observation_date are 100% identical
    mutated = df.copy()
    future_mask = mutated["order_date"] > obs_date
    mutated.loc[future_mask, "amount"] = mutated.loc[future_mask, "amount"] * 100.0
    feats_orig = compute_features_as_of(df, obs_date)
    feats_mut = compute_features_as_of(mutated, obs_date)
    pd.testing.assert_frame_equal(feats_orig, feats_mut)


def test_risk_thresholds():
    assert assign_risk_category(0.10) == "Low"
    assert assign_risk_category(0.45) == "Medium"
    assert assign_risk_category(0.75) == "High"
    assert assign_risk_category(0.92) == "Critical"


def test_financial_simulator_math():
    res = simulate_financial_impact(
        num_targeted=1000,
        response_rate=30.0,
        retention_rate=50.0,
        avg_customer_value=500.0,
        discount_pct=10.0,
        campaign_cost_per_customer=10.0,
    )
    assert res["responded_customers"] == 300
    assert res["retained_customers"] == 150
    assert res["gross_recovered_revenue"] == 75000.0
    assert res["discount_cost"] == 7500.0
    assert res["campaign_cost"] == 10000.0
    assert res["net_benefit"] == 57500.0
    assert res["roi_pct"] > 300.0

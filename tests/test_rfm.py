"""Unit tests for RFM scoring and segment mapping."""

from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.analytics.rfm import calculate_rfm, map_rfm_segment


def test_rfm_scoring_and_segments():
    df = pd.DataFrame([
        # Champion: very recent, frequent, high spend
        {"order_id": "O1", "customer_id": "C1", "order_date": "2026-12-18", "amount": 500},
        {"order_id": "O2", "customer_id": "C1", "order_date": "2026-12-10", "amount": 600},
        {"order_id": "O3", "customer_id": "C1", "order_date": "2026-11-28", "amount": 700},
        {"order_id": "O4", "customer_id": "C1", "order_date": "2026-11-05", "amount": 400},
        # Moderate recent
        {"order_id": "O5", "customer_id": "C2", "order_date": "2026-12-01", "amount": 150},
        {"order_id": "O6", "customer_id": "C2", "order_date": "2026-10-15", "amount": 150},
        # Mid
        {"order_id": "O7", "customer_id": "C3", "order_date": "2026-09-01", "amount": 200},
        {"order_id": "O8", "customer_id": "C3", "order_date": "2026-07-01", "amount": 100},
        # Dormant
        {"order_id": "O9", "customer_id": "C4", "order_date": "2025-05-01", "amount": 45},
        # New / low freq
        {"order_id": "O10", "customer_id": "C5", "order_date": "2026-12-19", "amount": 90},
    ])
    rfm = calculate_rfm(df, reference_date=pd.Timestamp("2026-12-20"))
    assert len(rfm) == 5
    assert set(rfm["r_score"]).issubset({1, 2, 3, 4, 5})
    assert set(rfm["f_score"]).issubset({1, 2, 3, 4, 5})
    assert set(rfm["m_score"]).issubset({1, 2, 3, 4, 5})

    c1 = rfm.loc[rfm["customer_id"] == "C1"].iloc[0]
    c4 = rfm.loc[rfm["customer_id"] == "C4"].iloc[0]
    assert c1["recency"] == 2
    assert c1["frequency"] == 4
    assert c1["monetary"] == 2200.0
    assert c1["segment"] == "Champions"
    assert c4["r_score"] == 1
    assert map_rfm_segment(5, 5, 5) == "Champions"
    assert map_rfm_segment(2, 5, 5) == "Can't Lose Them"

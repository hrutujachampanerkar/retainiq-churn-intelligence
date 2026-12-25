"""Integration tests against FastAPI endpoints using the seeded RetainIQ database."""

from __future__ import annotations

import sys
from pathlib import Path
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.main import app

client = TestClient(app)


def test_health_and_dashboard_endpoints():
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
    assert r.json()["model_loaded"] is True

    ov = client.get("/api/dashboard/overview")
    assert ov.status_code == 200
    body = ov.json()
    assert body["total_customers"] >= 5000
    assert body["revenue_at_risk"] > 0
    assert len(body["kpis"]) == 6
    assert len(body["monthly_trend"]) > 0


def test_customers_rfm_model_and_reports():
    c = client.get("/api/customers?page=1&page_size=10")
    assert c.status_code == 200
    items = c.json()["items"]
    assert len(items) == 10

    cid = items[0]["customer_id"]
    det = client.get(f"/api/customers/{cid}")
    assert det.status_code == 200
    assert det.json()["explanation"] is not None
    assert len(det.json()["recommendations"]) >= 1

    rfm = client.get("/api/analytics/rfm")
    assert rfm.status_code == 200
    assert len(rfm.json()["segments"]) > 0
    assert len(rfm.json()["matrix"]) == 25

    m = client.get("/api/model/metrics")
    assert m.status_code == 200
    assert m.json()["best_metrics"]["roc_auc"] > 0.70

    fi = client.get("/api/model/feature-importance")
    assert fi.status_code == 200
    assert len(fi.json()["features"]) > 5

    pred = client.post("/api/model/predict", json={
        "recency": 140, "frequency": 3, "monetary": 220, "avg_order_value": 73,
        "tenure_days": 300, "avg_gap_days": 50, "gap_trend_ratio": 2.8,
        "orders_last_90d": 0, "spend_last_90d": 0, "avg_discount_pct": 12,
        "return_rate": 0.1, "support_tickets": 2, "satisfaction_score": 2.8,
        "email_opt_in": 0, "category_diversity": 2,
    })
    assert pred.status_code == 200
    assert 0.0 <= pred.json()["probability"] <= 1.0

    pdf = client.get("/api/reports/executive-summary?format=pdf")
    assert pdf.status_code == 200
    assert pdf.headers["content-type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    csv_exp = client.get("/api/customers/export")
    assert csv_exp.status_code == 200
    assert "customer_id" in csv_exp.text

    qual = client.get("/api/quality/report")
    assert qual.status_code == 200
    assert qual.json()["total_records"] > 50000

    sim = client.post("/api/recommendations/simulate", json={
        "num_targeted": 600, "response_rate": 25, "retention_rate": 40,
        "avg_customer_value": 600, "discount_pct": 10, "campaign_cost_per_customer": 8,
    })
    assert sim.status_code == 200
    assert sim.json()["retained_customers"] == 60

"""Unit tests for data ingestion validation, column auto-mapping, and deduplication."""

from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from app.data_ingestion.validator import detect_column_mapping, validate_and_clean_transactions


def test_column_mapping_and_cleaning():
    raw = pd.DataFrame([
        {"Client_ID": "CUST-1", "Purchase Date": "2026-10-01", "Total": "$120.50", "Invoice_ID": "INV-1"},
        {"Client_ID": "CUST-1", "Purchase Date": "2026-10-01", "Total": "$120.50", "Invoice_ID": "INV-1"},  # duplicate
        {"Client_ID": None, "Purchase Date": "2026-10-02", "Total": "50", "Invoice_ID": "INV-2"},           # null cust
        {"Client_ID": "CUST-2", "Purchase Date": "not-a-date", "Total": "40", "Invoice_ID": "INV-3"},       # bad date
        {"Client_ID": "CUST-2", "Purchase Date": "2026-10-03", "Total": "-15", "Invoice_ID": "INV-4"},      # negative amt
        {"Client_ID": "CUST-3", "Purchase Date": "2026-10-05", "Total": "89.99", "Invoice_ID": "INV-5"},
    ])
    mapping = detect_column_mapping(raw)
    assert mapping["customer_id"] == "Client_ID"
    assert mapping["order_date"] == "Purchase Date"
    assert mapping["amount"] == "Total"

    res = validate_and_clean_transactions(raw)
    assert res.is_valid
    assert res.total_rows == 6
    assert res.accepted_rows == 2
    assert res.duplicate_rows == 1
    assert res.invalid_rows == 3


def test_missing_required_columns_rejected():
    raw = pd.DataFrame([{"foo": 1, "bar": 2}])
    res = validate_and_clean_transactions(raw)
    assert not res.is_valid
    assert len(res.errors) > 0

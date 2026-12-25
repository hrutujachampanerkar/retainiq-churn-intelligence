"""Seed database with sample parquet dataset, compute RFM, and train churn models.

Usage:
    cd backend && python seed_db.py
"""

from __future__ import annotations

import sys
from pathlib import Path

# Ensure backend directory is on sys.path
BACKEND_DIR = Path(__file__).resolve().parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import settings
from app.database.session import SessionLocal, init_db
from app.pipeline.status import sync_default_dataset


def main() -> None:
    print("Initializing RetainIQ database...")
    init_db()
    data_path = settings.resolve_path(settings.DATA_PATH)
    if not data_path.exists():
        print(f"Sample dataset missing at {data_path}. Generating now...")
        root_dir = BACKEND_DIR.parent
        sys.path.insert(0, str(root_dir))
        from data.sample_generator import generate_dataset
        df = generate_dataset(n_customers=6000, months=30, seed=42)
        data_path.parent.mkdir(parents=True, exist_ok=True)
        df.to_parquet(data_path, index=False)
        df.tail(500).to_csv(data_path.parent / "sample_upload.csv", index=False)

    db = SessionLocal()
    try:
        print(f"Ingesting {data_path.name}, calculating RFM, and training churn models...")
        result = sync_default_dataset(db, replace_existing=True)
        if result["status"] != "success":
            print(f"Seed failed: {result}")
            sys.exit(1)
        ing = result["ingestion"]
        proc = result["processing"]
        print(
            f"Done! Customers: {ing['new_customers']:,} | Orders: {ing['new_orders']:,} | "
            f"Best model: {proc['model_name']} ({proc['model_version']}) | "
            f"ROC-AUC: {proc['best_roc_auc']:.4f}"
        )
    finally:
        db.close()


if __name__ == "__main__":
    main()

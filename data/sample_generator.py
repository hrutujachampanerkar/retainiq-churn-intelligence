"""Deterministic synthetic e-commerce dataset generator for RetainIQ.

Generates 6,000 realistic customers with 2.5+ years of transaction history
(seed=42), including natural seasonality, heterogeneous customer archetypes
(Champions, Loyal, At-Risk, Hibernating, New), realistic churn dynamics,
product categories, payment methods, regions, acquisition channels,
discounts, and returns.

Usage:
    python data/sample_generator.py
    python data/sample_generator.py --customers 8000 --seed 42 --output data/sample.parquet
"""

from __future__ import annotations

import argparse
from datetime import datetime, timedelta
from pathlib import Path
import numpy as np
import pandas as pd


PRODUCT_CATEGORIES = [
    ("Electronics", 185.0, 0.55),
    ("Home & Kitchen", 78.0, 0.45),
    ("Apparel", 54.0, 0.42),
    ("Beauty & Wellness", 42.0, 0.38),
    ("Sports & Outdoors", 96.0, 0.48),
    ("Subscription Box", 39.0, 0.15),
    ("Books & Media", 28.0, 0.35),
]

PAYMENT_METHODS = ["Credit Card", "Debit Card", "UPI / Digital Wallet", "PayPal", "Buy Now Pay Later"]
PAYMENT_WEIGHTS = [0.40, 0.22, 0.18, 0.13, 0.07]

LOCATIONS = [
    "New York, US", "San Francisco, US", "Chicago, US", "Austin, US", "Seattle, US",
    "London, UK", "Manchester, UK", "Toronto, CA", "Vancouver, CA", "Sydney, AU",
    "Berlin, DE", "Mumbai, IN", "Bengaluru, IN", "Singapore, SG",
]

CHANNELS = ["Organic Search", "Paid Social", "Referral", "Email Campaign", "Direct", "Affiliate"]
CHANNEL_WEIGHTS = [0.28, 0.24, 0.16, 0.13, 0.12, 0.07]

# Archetype configs: (weight, base_monthly_orders, avg_spend_mult, churn_monthly_hazard, ticket_rate)
ARCHETYPES = {
    "champion": (0.14, 1.55, 1.55, 0.012, 0.06),
    "loyal": (0.24, 0.85, 1.15, 0.030, 0.12),
    "promising": (0.18, 0.55, 0.95, 0.055, 0.18),
    "at_risk": (0.24, 0.45, 0.85, 0.115, 0.32),
    "dormant": (0.20, 0.32, 0.70, 0.185, 0.42),
}


def generate_dataset(
    n_customers: int = 6000,
    months: int = 30,
    seed: int = 42,
    end_date: str = "2026-12-20",
) -> pd.DataFrame:
    """Generate realistic transactional e-commerce dataset."""
    rng = np.random.default_rng(seed)
    end_dt = pd.Timestamp(end_date)
    start_dt = end_dt - pd.DateOffset(months=months)
    total_days = (end_dt - start_dt).days

    archetype_names = list(ARCHETYPES.keys())
    archetype_weights = [ARCHETYPES[k][0] for k in archetype_names]
    cat_names = [c[0] for c in PRODUCT_CATEGORIES]
    cat_means = np.array([c[1] for c in PRODUCT_CATEGORIES])
    cat_sigmas = np.array([c[2] for c in PRODUCT_CATEGORIES])
    cat_probs = np.array([0.16, 0.17, 0.21, 0.16, 0.11, 0.09, 0.10])

    # Seasonal monthly demand multipliers (Nov/Dec peak)
    seasonal_mult = {
        1: 0.88, 2: 0.85, 3: 0.94, 4: 0.96, 5: 1.00, 6: 0.98,
        7: 1.02, 8: 0.99, 9: 1.01, 10: 1.08, 11: 1.28, 12: 1.34,
    }

    records = []
    order_seq = 100001

    for i in range(1, n_customers + 1):
        customer_id = f"CUST-{i:05d}"
        arch = rng.choice(archetype_names, p=archetype_weights)
        _, base_freq, spend_mult, churn_hazard, ticket_rate = ARCHETYPES[arch]

        location = rng.choice(LOCATIONS)
        channel = rng.choice(CHANNELS, p=CHANNEL_WEIGHTS)
        preferred_payment = rng.choice(PAYMENT_METHODS, p=PAYMENT_WEIGHTS)
        preferred_cat_idx = int(rng.choice(len(cat_names), p=cat_probs))
        satisfaction_base = float(np.clip(rng.normal(4.35 if arch in ("champion", "loyal") else 3.35, 0.55), 1.0, 5.0))
        support_tickets = int(rng.poisson(ticket_rate * 4.5))
        email_opt_in = int(rng.random() < (0.82 if arch in ("champion", "loyal") else 0.52))

        # Customer signup date: mostly earlier, some newer cohorts
        if arch == "promising":
            signup_offset = int(rng.integers(int(total_days * 0.45), max(int(total_days * 0.92), 1)))
        else:
            signup_offset = int(rng.integers(0, max(int(total_days * 0.65), 1)))
        signup_dt = start_dt + pd.Timedelta(days=signup_offset)

        # Simulate active lifespan using hazard rate (introduces genuine churn behavior)
        active_days_available = max((end_dt - signup_dt).days, 30)
        # Some customers remain active until end_dt; others drop off earlier
        if rng.random() < (0.18 if arch == "champion" else 0.35 if arch == "loyal" else 0.72):
            months_to_churn = max(1.0, rng.exponential(scale=1.0 / max(churn_hazard, 0.01)))
            stop_dt = min(end_dt, signup_dt + pd.Timedelta(days=int(months_to_churn * 30)))
        else:
            stop_dt = end_dt

        # First order happens near signup
        current_dt = signup_dt + pd.Timedelta(days=int(rng.integers(0, 10)))
        customer_orders = 0

        while current_dt <= stop_dt and customer_orders < 85:
            season = seasonal_mult[current_dt.month]
            # Choose category with 55% affinity to preferred category
            if rng.random() < 0.55:
                cat_idx = preferred_cat_idx
            else:
                cat_idx = int(rng.choice(len(cat_names), p=cat_probs))

            # Log-normal order amount scaled by customer archetype
            raw_amt = rng.lognormal(mean=np.log(cat_means[cat_idx] * spend_mult), sigma=cat_sigmas[cat_idx])
            quantity = int(np.clip(rng.poisson(1.15) + 1, 1, 6))
            discount_pct = float(
                rng.choice([0.0, 5.0, 10.0, 15.0, 20.0, 25.0], p=[0.48, 0.16, 0.17, 0.09, 0.06, 0.04])
            )
            gross = raw_amt * (0.65 + 0.35 * quantity)
            amount = round(float(np.clip(gross * (1.0 - discount_pct / 100.0), 8.5, 4500.0)), 2)

            payment = preferred_payment if rng.random() < 0.78 else rng.choice(PAYMENT_METHODS, p=PAYMENT_WEIGHTS)
            returned = int(rng.random() < (0.04 if arch in ("champion", "loyal") else 0.11))

            records.append({
                "order_id": f"ORD-{order_seq}",
                "customer_id": customer_id,
                "order_date": current_dt.strftime("%Y-%m-%d"),
                "amount": amount,
                "quantity": quantity,
                "discount_pct": discount_pct,
                "product_category": cat_names[cat_idx],
                "payment_method": payment,
                "location": location,
                "acquisition_channel": channel,
                "signup_date": signup_dt.strftime("%Y-%m-%d"),
                "support_tickets": support_tickets,
                "satisfaction_score": round(float(np.clip(satisfaction_base + rng.normal(0, 0.25), 1.0, 5.0)), 2),
                "email_opt_in": email_opt_in,
                "returned": returned,
            })
            order_seq += 1
            customer_orders += 1

            # Inter-purchase interval (decays slower for higher frequency customers)
            effective_freq = max(base_freq * season, 0.18)
            mean_gap_days = 30.0 / effective_freq
            # Slight slowdown signal for at_risk/dormant near stop date
            if arch in ("at_risk", "dormant") and (stop_dt - current_dt).days < 120:
                mean_gap_days *= 1.45
            gap = int(np.clip(rng.gamma(shape=2.0, scale=mean_gap_days / 2.0), 4, 210))
            current_dt = current_dt + pd.Timedelta(days=gap)

        # Guarantee at least 1 order per customer
        if customer_orders == 0:
            cat_idx = preferred_cat_idx
            amount = round(float(np.clip(rng.lognormal(np.log(cat_means[cat_idx] * spend_mult), cat_sigmas[cat_idx]), 12.0, 1200.0)), 2)
            records.append({
                "order_id": f"ORD-{order_seq}",
                "customer_id": customer_id,
                "order_date": signup_dt.strftime("%Y-%m-%d"),
                "amount": amount,
                "quantity": 1,
                "discount_pct": 0.0,
                "product_category": cat_names[cat_idx],
                "payment_method": preferred_payment,
                "location": location,
                "acquisition_channel": channel,
                "signup_date": signup_dt.strftime("%Y-%m-%d"),
                "support_tickets": support_tickets,
                "satisfaction_score": round(satisfaction_base, 2),
                "email_opt_in": email_opt_in,
                "returned": 0,
            })
            order_seq += 1

    df = pd.DataFrame(records)
    df["order_date"] = pd.to_datetime(df["order_date"])
    df["signup_date"] = pd.to_datetime(df["signup_date"])
    df = df.sort_values(["order_date", "order_id"]).reset_index(drop=True)
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic RetainIQ dataset")
    parser.add_argument("--customers", type=int, default=6000, help="Number of customers")
    parser.add_argument("--months", type=int, default=30, help="History length in months")
    parser.add_argument("--seed", type=int, default=42, help="Random seed")
    parser.add_argument("--output", type=str, default="data/sample.parquet", help="Output parquet path")
    parser.add_argument("--csv-sample", type=str, default="data/sample_upload.csv", help="Small CSV sample for upload demos")
    args = parser.parse_args()

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    df = generate_dataset(n_customers=args.customers, months=args.months, seed=args.seed)
    df.to_parquet(out_path, index=False)

    # Also save a handy small CSV sample for testing the drag-and-drop CSV uploader
    csv_path = Path(args.csv_sample)
    df.tail(500).to_csv(csv_path, index=False)

    print(
        f"Generated {len(df):,} transactions across {df['customer_id'].nunique():,} customers "
        f"({df['order_date'].min().date()} to {df['order_date'].max().date()}) -> {out_path}"
    )
    print(f"Total GMV: ${df['amount'].sum():,.2f} | Avg order: ${df['amount'].mean():,.2f}")
    print(f"Sample CSV for upload testing written to {csv_path}")


if __name__ == "__main__":
    main()

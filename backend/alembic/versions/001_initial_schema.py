"""Initial RetainIQ schema.

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-12-23
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "customers",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.String(64), nullable=False, unique=True),
        sa.Column("location", sa.String(120), nullable=True),
        sa.Column("acquisition_channel", sa.String(64), nullable=True),
        sa.Column("signup_date", sa.Date(), nullable=True),
        sa.Column("preferred_category", sa.String(80), nullable=True),
        sa.Column("preferred_payment", sa.String(80), nullable=True),
        sa.Column("support_tickets", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("satisfaction_score", sa.Float(), nullable=False, server_default="3.8"),
        sa.Column("email_opt_in", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("total_orders", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_spent", sa.Float(), nullable=False, server_default="0"),
        sa.Column("avg_order_value", sa.Float(), nullable=False, server_default="0"),
        sa.Column("avg_discount_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("return_rate", sa.Float(), nullable=False, server_default="0"),
        sa.Column("first_order_date", sa.Date(), nullable=True),
        sa.Column("last_order_date", sa.Date(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_customers_customer_id", "customers", ["customer_id"], unique=True)
    op.create_index("ix_customers_location", "customers", ["location"])
    op.create_index("ix_customers_acquisition_channel", "customers", ["acquisition_channel"])

    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("order_id", sa.String(64), nullable=False, unique=True),
        sa.Column("customer_id", sa.String(64), sa.ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False),
        sa.Column("order_date", sa.Date(), nullable=False),
        sa.Column("amount", sa.Float(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("discount_pct", sa.Float(), nullable=False, server_default="0"),
        sa.Column("product_category", sa.String(80), nullable=True),
        sa.Column("payment_method", sa.String(80), nullable=True),
        sa.Column("location", sa.String(120), nullable=True),
        sa.Column("returned", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_orders_order_id", "orders", ["order_id"], unique=True)
    op.create_index("ix_orders_customer_date", "orders", ["customer_id", "order_date"])

    op.create_table(
        "rfm_scores",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.String(64), sa.ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("recency", sa.Integer(), nullable=False),
        sa.Column("frequency", sa.Integer(), nullable=False),
        sa.Column("monetary", sa.Float(), nullable=False),
        sa.Column("r_score", sa.Integer(), nullable=False),
        sa.Column("f_score", sa.Integer(), nullable=False),
        sa.Column("m_score", sa.Integer(), nullable=False),
        sa.Column("rfm_code", sa.String(10), nullable=False),
        sa.Column("rfm_total", sa.Integer(), nullable=False),
        sa.Column("segment", sa.String(64), nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=True),
        sa.Column("calculated_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "churn_labels",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.String(64), sa.ForeignKey("customers.customer_id", ondelete="CASCADE"), nullable=False, unique=True),
        sa.Column("observation_date", sa.Date(), nullable=True),
        sa.Column("horizon_days", sa.Integer(), nullable=False, server_default="90"),
        sa.Column("is_churned", sa.Boolean(), nullable=True),
        sa.Column("churn_probability", sa.Float(), nullable=False, server_default="0"),
        sa.Column("risk_category", sa.String(24), nullable=False, server_default="Low"),
        sa.Column("clv_estimate", sa.Float(), nullable=False, server_default="0"),
        sa.Column("revenue_at_risk", sa.Float(), nullable=False, server_default="0"),
        sa.Column("model_version", sa.String(64), nullable=False, server_default="untrained"),
        sa.Column("scored_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "model_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("model_name", sa.String(64), nullable=False),
        sa.Column("model_version", sa.String(64), nullable=False),
        sa.Column("roc_auc", sa.Float(), nullable=False),
        sa.Column("accuracy", sa.Float(), nullable=False),
        sa.Column("precision", sa.Float(), nullable=False),
        sa.Column("recall", sa.Float(), nullable=False),
        sa.Column("f1", sa.Float(), nullable=False),
        sa.Column("train_samples", sa.Integer(), nullable=False),
        sa.Column("test_samples", sa.Integer(), nullable=False),
        sa.Column("churn_rate_train", sa.Float(), nullable=False),
        sa.Column("metrics_json", sa.Text(), nullable=False),
        sa.Column("feature_importance_json", sa.Text(), nullable=False),
        sa.Column("metadata_json", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("trained_at", sa.DateTime(timezone=True), nullable=False),
    )

    op.create_table(
        "ingestion_logs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source_name", sa.String(255), nullable=False),
        sa.Column("source_type", sa.String(32), nullable=False, server_default="csv"),
        sa.Column("status", sa.String(32), nullable=False, server_default="success"),
        sa.Column("total_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("accepted_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("duplicate_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("invalid_rows", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("null_rates_json", sa.Text(), nullable=True),
        sa.Column("warnings_json", sa.Text(), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("ingestion_logs")
    op.drop_table("model_runs")
    op.drop_table("churn_labels")
    op.drop_table("rfm_scores")
    op.drop_table("orders")
    op.drop_table("customers")

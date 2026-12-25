"""SQLAlchemy ORM models for RetainIQ."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    Index,
)
from sqlalchemy.orm import relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(String(64), unique=True, index=True, nullable=False)
    location = Column(String(120), nullable=True, index=True)
    acquisition_channel = Column(String(64), nullable=True, index=True)
    signup_date = Column(Date, nullable=True)
    preferred_category = Column(String(80), nullable=True)
    preferred_payment = Column(String(80), nullable=True)
    support_tickets = Column(Integer, default=0, nullable=False)
    satisfaction_score = Column(Float, default=3.8, nullable=False)
    email_opt_in = Column(Boolean, default=True, nullable=False)

    # Pre-aggregated metrics refreshed on ingestion/reprocess
    total_orders = Column(Integer, default=0, nullable=False)
    total_spent = Column(Float, default=0.0, nullable=False)
    avg_order_value = Column(Float, default=0.0, nullable=False)
    avg_discount_pct = Column(Float, default=0.0, nullable=False)
    return_rate = Column(Float, default=0.0, nullable=False)
    first_order_date = Column(Date, nullable=True)
    last_order_date = Column(Date, nullable=True)

    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    # Relationships
    orders = relationship("Order", back_populates="customer", cascade="all, delete-orphan")
    rfm_score = relationship("RFMScore", back_populates="customer", uselist=False, cascade="all, delete-orphan")
    churn_label = relationship("ChurnLabel", back_populates="customer", uselist=False, cascade="all, delete-orphan")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String(64), unique=True, index=True, nullable=False)
    customer_id = Column(
        String(64),
        ForeignKey("customers.customer_id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    order_date = Column(Date, index=True, nullable=False)
    amount = Column(Float, nullable=False)
    quantity = Column(Integer, default=1, nullable=False)
    discount_pct = Column(Float, default=0.0, nullable=False)
    product_category = Column(String(80), nullable=True, index=True)
    payment_method = Column(String(80), nullable=True)
    location = Column(String(120), nullable=True)
    returned = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    customer = relationship("Customer", back_populates="orders")

    __table_args__ = (
        Index("ix_orders_customer_date", "customer_id", "order_date"),
    )


class RFMScore(Base):
    __tablename__ = "rfm_scores"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(
        String(64),
        ForeignKey("customers.customer_id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    recency = Column(Integer, nullable=False)
    frequency = Column(Integer, nullable=False)
    monetary = Column(Float, nullable=False)
    r_score = Column(Integer, nullable=False)
    f_score = Column(Integer, nullable=False)
    m_score = Column(Integer, nullable=False)
    rfm_code = Column(String(10), nullable=False)
    rfm_total = Column(Integer, nullable=False)
    segment = Column(String(64), nullable=False, index=True)
    snapshot_date = Column(Date, nullable=True)
    calculated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    customer = relationship("Customer", back_populates="rfm_score")


class ChurnLabel(Base):
    __tablename__ = "churn_labels"

    id = Column(Integer, primary_key=True, index=True)
    customer_id = Column(
        String(64),
        ForeignKey("customers.customer_id", ondelete="CASCADE"),
        unique=True,
        index=True,
        nullable=False,
    )
    observation_date = Column(Date, nullable=True)
    horizon_days = Column(Integer, default=90, nullable=False)
    is_churned = Column(Boolean, nullable=True)  # Ground-truth from historical window
    churn_probability = Column(Float, default=0.0, nullable=False, index=True)
    risk_category = Column(String(24), default="Low", nullable=False, index=True)
    clv_estimate = Column(Float, default=0.0, nullable=False)
    revenue_at_risk = Column(Float, default=0.0, nullable=False)
    model_version = Column(String(64), default="untrained", nullable=False)
    scored_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    customer = relationship("Customer", back_populates="churn_label")


class ModelRun(Base):
    __tablename__ = "model_runs"

    id = Column(Integer, primary_key=True, index=True)
    model_name = Column(String(64), nullable=False)
    model_version = Column(String(64), nullable=False)
    roc_auc = Column(Float, nullable=False)
    accuracy = Column(Float, nullable=False)
    precision = Column(Float, nullable=False)
    recall = Column(Float, nullable=False)
    f1 = Column(Float, nullable=False)
    train_samples = Column(Integer, nullable=False)
    test_samples = Column(Integer, nullable=False)
    churn_rate_train = Column(Float, nullable=False)
    metrics_json = Column(Text, nullable=False)
    feature_importance_json = Column(Text, nullable=False)
    metadata_json = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    trained_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class IngestionLog(Base):
    __tablename__ = "ingestion_logs"

    id = Column(Integer, primary_key=True, index=True)
    source_name = Column(String(255), nullable=False)
    source_type = Column(String(32), default="csv", nullable=False)
    status = Column(String(32), default="success", nullable=False)
    total_rows = Column(Integer, default=0, nullable=False)
    accepted_rows = Column(Integer, default=0, nullable=False)
    duplicate_rows = Column(Integer, default=0, nullable=False)
    invalid_rows = Column(Integer, default=0, nullable=False)
    null_rates_json = Column(Text, nullable=True)
    warnings_json = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

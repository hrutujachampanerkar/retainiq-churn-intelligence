"""Pydantic schemas for RetainIQ REST API."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = "ok"
    app: str = "RetainIQ"
    database: str = "connected"
    model_loaded: bool = False


class KPIItem(BaseModel):
    label: str
    value: float
    formatted: str
    delta: float
    delta_label: str
    trend: List[float] = Field(default_factory=list)
    good_direction: str = "up"  # "up" or "down"


class MonthlyTrendPoint(BaseModel):
    month: str
    revenue: float
    orders: int
    active_customers: int
    avg_order_value: float
    new_customers: int


class RiskDistributionItem(BaseModel):
    risk_category: str
    customer_count: int
    pct: float
    revenue_at_risk: float
    total_clv: float


class DashboardOverviewResponse(BaseModel):
    total_customers: int
    total_orders: int
    total_revenue: float
    churn_rate: float
    retention_rate: float
    avg_order_value: float
    avg_clv: float
    revenue_at_risk: float
    high_risk_customers: int
    date_range_start: Optional[str] = None
    date_range_end: Optional[str] = None
    kpis: List[KPIItem]
    monthly_trend: List[MonthlyTrendPoint]
    risk_distribution: List[RiskDistributionItem]
    probability_histogram: List[Dict[str, Any]]
    top_at_risk: List[Dict[str, Any]]
    category_breakdown: List[Dict[str, Any]]
    channel_breakdown: List[Dict[str, Any]]
    available_segments: List[str]
    available_channels: List[str]


class CustomerSummary(BaseModel):
    customer_id: str
    location: Optional[str] = None
    acquisition_channel: Optional[str] = None
    preferred_category: Optional[str] = None
    recency: int
    frequency: int
    monetary: float
    r_score: int
    f_score: int
    m_score: int
    rfm_code: str
    segment: str
    churn_probability: float
    risk_category: str
    clv_estimate: float
    revenue_at_risk: float
    avg_order_value: float
    satisfaction_score: float
    support_tickets: int
    last_order_date: Optional[str] = None


class CustomersPageResponse(BaseModel):
    items: List[CustomerSummary]
    total: int
    page: int
    page_size: int
    total_pages: int


class RecommendationItem(BaseModel):
    id: str
    problem: str
    action: str
    benefit: str
    priority: str  # Critical, High, Medium, Low
    reason: str
    expected_lift_pct: float
    estimated_cost_per_customer: float
    channel: str


class PredictRequest(BaseModel):
    recency: float = Field(..., ge=0)
    frequency: float = Field(..., ge=1)
    monetary: float = Field(..., ge=0)
    avg_order_value: float = Field(default=85.0, ge=0)
    tenure_days: float = Field(default=180.0, ge=0)
    avg_gap_days: float = Field(default=35.0, ge=0)
    gap_trend_ratio: float = Field(default=1.0, ge=0)
    orders_last_90d: float = Field(default=1.0, ge=0)
    spend_last_90d: float = Field(default=85.0, ge=0)
    avg_discount_pct: float = Field(default=5.0, ge=0, le=100)
    return_rate: float = Field(default=0.05, ge=0, le=1)
    support_tickets: float = Field(default=0.0, ge=0)
    satisfaction_score: float = Field(default=4.0, ge=1, le=5)
    email_opt_in: int = Field(default=1, ge=0, le=1)
    category_diversity: float = Field(default=2.0, ge=1)


class PredictResponse(BaseModel):
    probability: float
    risk_category: str
    expected_loss_note: str
    top_factors: List[Dict[str, Any]] = Field(default_factory=list)


class SimulatorRequest(BaseModel):
    num_targeted: int = Field(default=500, ge=1, le=100000)
    response_rate: float = Field(default=28.0, ge=0, le=100)
    retention_rate: float = Field(default=45.0, ge=0, le=100)
    avg_customer_value: float = Field(default=620.0, ge=0)
    discount_pct: float = Field(default=12.0, ge=0, le=90)
    campaign_cost_per_customer: float = Field(default=8.5, ge=0)


class SimulatorResponse(BaseModel):
    num_targeted: int
    responded_customers: int
    retained_customers: int
    gross_recovered_revenue: float
    discount_cost: float
    campaign_cost: float
    total_cost: float
    net_benefit: float
    roi_pct: float
    breakeven_retention_rate: float
    payback_ratio: float

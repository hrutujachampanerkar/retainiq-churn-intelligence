export interface KPIItem {
  label: string;
  value: number;
  formatted: string;
  delta: number;
  delta_label: string;
  trend: number[];
  good_direction: 'up' | 'down';
}

export interface MonthlyTrendPoint {
  month: string;
  revenue: number;
  orders: number;
  active_customers: number;
  avg_order_value: number;
  new_customers: number;
}

export interface RiskDistributionItem {
  risk_category: string;
  customer_count: number;
  pct: number;
  revenue_at_risk: number;
  total_clv: number;
}

export interface CustomerSummary {
  customer_id: string;
  location: string | null;
  acquisition_channel: string | null;
  preferred_category: string | null;
  recency: number;
  frequency: number;
  monetary: number;
  r_score: number;
  f_score: number;
  m_score: number;
  rfm_code: string;
  segment: string;
  churn_probability: number;
  risk_category: string;
  clv_estimate: number;
  revenue_at_risk: number;
  avg_order_value: number;
  satisfaction_score: number;
  support_tickets: number;
  last_order_date: string | null;
}

export interface DashboardOverview {
  total_customers: number;
  total_orders: number;
  total_revenue: number;
  churn_rate: number;
  retention_rate: number;
  avg_order_value: number;
  avg_clv: number;
  revenue_at_risk: number;
  high_risk_customers: number;
  date_range_start: string | null;
  date_range_end: string | null;
  kpis: KPIItem[];
  monthly_trend: MonthlyTrendPoint[];
  risk_distribution: RiskDistributionItem[];
  probability_histogram: { bucket: string; count: number; midpoint: number }[];
  top_at_risk: Array<{
    customer_id: string;
    segment: string;
    recency: number;
    frequency: number;
    monetary: number;
    churn_probability: number;
    risk_category: string;
    revenue_at_risk: number;
    clv_estimate: number;
    preferred_category: string;
  }>;
  category_breakdown: { category: string; revenue: number; orders: number }[];
  channel_breakdown: { channel: string; customers: number; churn_rate: number; revenue: number }[];
  available_segments: string[];
  available_channels: string[];
}

export interface RFMSegmentStat {
  segment: string;
  description: string;
  color: string;
  customer_count: number;
  customer_pct: number;
  total_revenue: number;
  revenue_pct: number;
  avg_monetary: number;
  avg_recency: number;
  avg_frequency: number;
  avg_churn_prob: number;
  revenue_at_risk: number;
}

export interface RFMMatrixCell {
  r_score: number;
  f_score: number;
  count: number;
  avg_monetary: number;
  avg_churn_prob: number;
  segment: string;
}

export interface RFMSummary {
  total_customers: number;
  total_revenue: number;
  segments: RFMSegmentStat[];
  matrix: RFMMatrixCell[];
}

export interface ModelMetricSet {
  roc_auc: number;
  accuracy: number;
  precision: number;
  recall: number;
  f1: number;
  confusion_matrix: number[][];
  roc_curve: { fpr: number; tpr: number }[];
}

export interface ModelMetricsResponse {
  model_name: string;
  model_version: string;
  trained_at: string;
  observation_date: string | null;
  horizon_days: number;
  train_samples: number;
  test_samples: number;
  churn_rate_train: number;
  churn_rate_test: number;
  best_metrics: ModelMetricSet;
  model_comparison: Record<string, ModelMetricSet>;
}

export interface FeatureImportanceItem {
  feature: string;
  label: string;
  importance: number;
  raw_weight: number;
}

export interface FeatureImportanceResponse {
  model_name: string;
  model_version: string;
  shap_available: boolean;
  method: string;
  features: FeatureImportanceItem[];
}

export interface RecommendationItem {
  id: string;
  problem: string;
  action: string;
  benefit: string;
  priority: string;
  reason: string;
  expected_lift_pct: number;
  estimated_cost_per_customer: number;
  channel: string;
}

export interface CustomerDetail {
  customer: CustomerSummary;
  profile: {
    signup_date: string | null;
    first_order_date: string | null;
    preferred_payment: string | null;
    avg_discount_pct: number;
    return_rate: number;
    email_opt_in: boolean;
  };
  orders: Array<{
    order_id: string;
    order_date: string;
    amount: number;
    quantity: number;
    discount_pct: number;
    product_category: string;
    payment_method: string;
    returned: boolean;
  }>;
  explanation: {
    method: string;
    shap_available: boolean;
    predicted_probability: number;
    top_risk_drivers: Array<{ feature: string; label: string; value: number; baseline: number; impact: number; direction: string }>;
    top_protective_factors: Array<{ feature: string; label: string; value: number; baseline: number; impact: number; direction: string }>;
    all_contributions: Array<{ feature: string; label: string; value: number; baseline: number; impact: number; direction: string }>;
  } | null;
  recommendations: RecommendationItem[];
}

export interface Playbook {
  risk_category: string;
  threshold: string;
  color: string;
  headline: string;
  customer_count: number;
  revenue_at_risk: number;
  avg_clv: number;
  recommendations: RecommendationItem[];
}

export interface SimulatorInput {
  num_targeted: number;
  response_rate: number;
  retention_rate: number;
  avg_customer_value: number;
  discount_pct: number;
  campaign_cost_per_customer: number;
}

export interface SimulatorOutput {
  num_targeted: number;
  responded_customers: number;
  retained_customers: number;
  gross_recovered_revenue: number;
  discount_cost: number;
  campaign_cost: number;
  total_cost: number;
  net_benefit: number;
  roi_pct: number;
  breakeven_retention_rate: number;
  payback_ratio: number;
}

export interface GlobalFilters {
  segment: string;
  risk_category: string;
  channel: string;
  months: number;
}

export interface PipelineStatus {
  status: string;
  database_engine: string;
  last_updated: string;
  bigquery_connector: {
    configured: boolean;
    project_id: string | null;
    dataset: string | null;
    table: string | null;
    note: string;
  };
  model_status: {
    trained: boolean;
    model_name: string | null;
    model_version: string | null;
    last_trained: string | null;
    observation_date: string | null;
    horizon_days: number;
    metrics: ModelMetricSet | null;
  };
  data_quality: {
    status: string;
    quality_score: number;
    total_records: number;
    total_customers: number;
    rfm_scored_customers: number;
    churn_scored_customers: number;
    duplicate_records: number;
    duplicates_filtered_on_ingest: number;
    invalid_records: number;
    invalid_filtered_on_ingest: number;
    null_rates: Record<string, number>;
    date_range: { start: string | null; end: string | null };
    last_sync: string | null;
    ingestion_logs: Array<{
      id: number;
      source_name: string;
      source_type: string;
      status: string;
      total_rows: number;
      accepted_rows: number;
      duplicate_rows: number;
      invalid_rows: number;
      warnings: string[];
      error_message: string | null;
      created_at: string;
    }>;
  };
}

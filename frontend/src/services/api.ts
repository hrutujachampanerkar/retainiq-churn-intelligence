import type {
  CustomerDetail,
  CustomerSummary,
  DashboardOverview,
  FeatureImportanceResponse,
  GlobalFilters,
  ModelMetricsResponse,
  PipelineStatus,
  Playbook,
  RFMSummary,
  SimulatorInput,
  SimulatorOutput,
} from '../types';

const API_BASE = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/$/, '');

function buildUrl(path: string, params?: Record<string, string | number | undefined>) {
  const url = `${API_BASE}${path}`;
  if (!params) return url;
  const search = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== '' && v !== 'All') {
      search.set(k, String(v));
    }
  });
  const qs = search.toString();
  return qs ? `${url}?${qs}` : url;
}

async function fetchJson<T>(url: string, options?: RequestInit): Promise<T> {
  const res = await fetch(url, {
    headers: options?.body instanceof FormData ? undefined : { 'Content-Type': 'application/json' },
    ...options,
  });
  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const body = await res.json();
      if (body?.detail) message = String(body.detail);
    } catch {
      // ignore
    }
    throw new Error(message);
  }
  return res.json();
}

export const api = {
  getOverview(filters: GlobalFilters) {
    return fetchJson<DashboardOverview>(
      buildUrl('/api/dashboard/overview', {
        segment: filters.segment,
        risk_category: filters.risk_category,
        channel: filters.channel,
        months: filters.months,
      }),
    );
  },

  getCustomers(params: {
    search?: string;
    segment?: string;
    risk_category?: string;
    channel?: string;
    sort_by?: string;
    sort_dir?: string;
    page?: number;
    page_size?: number;
  }) {
    return fetchJson<{
      items: CustomerSummary[];
      total: number;
      page: number;
      page_size: number;
      total_pages: number;
    }>(buildUrl('/api/customers', params));
  },

  getCustomerDetail(customerId: string) {
    return fetchJson<CustomerDetail>(`${API_BASE}/api/customers/${encodeURIComponent(customerId)}`);
  },

  getCustomersExportUrl(params: {
    search?: string;
    segment?: string;
    risk_category?: string;
    channel?: string;
  }) {
    return buildUrl('/api/customers/export', params);
  },

  getExecutivePdfUrl(filters: { segment?: string; risk_category?: string }) {
    return buildUrl('/api/reports/executive-summary', { format: 'pdf', ...filters });
  },

  getRFM(filters: { risk_category?: string; channel?: string }) {
    return fetchJson<RFMSummary>(buildUrl('/api/analytics/rfm', filters));
  },

  getModelMetrics() {
    return fetchJson<ModelMetricsResponse>(`${API_BASE}/api/model/metrics`);
  },

  getFeatureImportance() {
    return fetchJson<FeatureImportanceResponse>(`${API_BASE}/api/model/feature-importance`);
  },

  getPredictions(limit = 15, risk_category?: string) {
    return fetchJson<{
      count: number;
      predictions: Array<{
        customer_id: string;
        segment: string;
        recency: number;
        frequency: number;
        monetary: number;
        churn_probability: number;
        risk_category: string;
        clv_estimate: number;
        revenue_at_risk: number;
        model_version: string;
      }>;
    }>(buildUrl('/api/model/predictions', { limit, risk_category }));
  },

  retrainModel() {
    return fetchJson<{
      status: string;
      best_model: string;
      model_version: string;
      customers_scored: number;
      best_metrics: Record<string, unknown>;
    }>(`${API_BASE}/api/model/train`, { method: 'POST' });
  },

  predictCustomer(payload: Record<string, number>) {
    return fetchJson<{
      probability: number;
      risk_category: string;
      expected_loss_note: string;
      top_factors: Array<{ feature: string; label: string; value: number; impact: number; direction: string }>;
    }>(`${API_BASE}/api/model/predict`, {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },

  getRecommendations() {
    return fetchJson<{ playbooks: Playbook[] }>(`${API_BASE}/api/recommendations`);
  },

  simulateROI(input: SimulatorInput) {
    return fetchJson<SimulatorOutput>(`${API_BASE}/api/recommendations/simulate`, {
      method: 'POST',
      body: JSON.stringify(input),
    });
  },

  getPipelineStatus() {
    return fetchJson<PipelineStatus>(`${API_BASE}/api/pipeline/status`);
  },

  async uploadFile(file: File, replaceExisting: boolean, autoReprocess: boolean) {
    const form = new FormData();
    form.append('file', file);
    form.append('replace_existing', String(replaceExisting));
    form.append('auto_reprocess', String(autoReprocess));
    return fetchJson<{
      status: string;
      source_name?: string;
      new_customers?: number;
      new_orders?: number;
      total_rows: number;
      accepted_rows: number;
      duplicate_rows: number;
      invalid_rows: number;
      column_mapping: Record<string, string>;
      null_rates: Record<string, number>;
      warnings: string[];
      errors: string[];
      processing?: Record<string, unknown>;
    }>(`${API_BASE}/api/data/upload-csv`, {
      method: 'POST',
      body: form,
    });
  },

  syncDataset(replaceExisting = true) {
    return fetchJson<Record<string, unknown>>(`${API_BASE}/api/data/sync?replace_existing=${replaceExisting}`, {
      method: 'POST',
    });
  },

  reprocessData(retrainModel = false) {
    return fetchJson<Record<string, unknown>>(`${API_BASE}/api/data/reprocess?retrain_model=${retrainModel}`, {
      method: 'POST',
    });
  },
};

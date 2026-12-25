import { useCallback, useEffect, useState } from 'react';
import { api } from '../services/api';
import type {
  DashboardOverview,
  FeatureImportanceResponse,
  GlobalFilters,
  ModelMetricsResponse,
  PipelineStatus,
  Playbook,
  RFMSummary,
} from '../types';

export function useDashboardOverview(filters: GlobalFilters, refreshKey = 0) {
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getOverview(filters);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard overview');
    } finally {
      setLoading(false);
    }
  }, [filters.segment, filters.risk_category, filters.channel, filters.months, refreshKey]);

  useEffect(() => {
    load();
  }, [load]);

  return { data, loading, error, reload: load };
}

export function useRFM(filters: GlobalFilters, refreshKey = 0) {
  const [data, setData] = useState<RFMSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getRFM({ risk_category: filters.risk_category, channel: filters.channel })
      .then((res) => active && setData(res))
      .catch((err) => active && setError(err instanceof Error ? err.message : 'Failed to load RFM'))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [filters.risk_category, filters.channel, refreshKey]);

  return { data, loading, error };
}

export function useChurn(refreshKey = 0) {
  const [metrics, setMetrics] = useState<ModelMetricsResponse | null>(null);
  const [importance, setImportance] = useState<FeatureImportanceResponse | null>(null);
  const [predictions, setPredictions] = useState<
    Array<{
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
    }>
  >([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [m, fi, p] = await Promise.all([
        api.getModelMetrics(),
        api.getFeatureImportance(),
        api.getPredictions(15),
      ]);
      setMetrics(m);
      setImportance(fi);
      setPredictions(p.predictions);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load model analytics');
    } finally {
      setLoading(false);
    }
  }, [refreshKey]);

  useEffect(() => {
    load();
  }, [load]);

  return { metrics, importance, predictions, loading, error, reload: load };
}

export function useRecommendations(refreshKey = 0) {
  const [playbooks, setPlaybooks] = useState<Playbook[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .getRecommendations()
      .then((res) => active && setPlaybooks(res.playbooks))
      .catch(() => active && setPlaybooks([]))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [refreshKey]);

  return { playbooks, loading };
}

export function usePipelineStatus(refreshKey = 0) {
  const [status, setStatus] = useState<PipelineStatus | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getPipelineStatus();
      setStatus(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load pipeline status');
    } finally {
      setLoading(false);
    }
  }, [refreshKey]);

  useEffect(() => {
    load();
  }, [load]);

  return { status, loading, error, reload: load };
}

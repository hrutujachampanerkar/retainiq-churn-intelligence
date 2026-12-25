import React, { useState } from 'react';
import { Activity, CheckCircle2, Database, RefreshCw, Server, Sparkles } from 'lucide-react';
import { api } from '../services/api';
import { usePipelineStatus } from '../hooks/useData';
import { FileUploader } from '../components/file-uploader/FileUploader';
import { Badge, Card, ErrorState, LoadingState, SectionHeader } from '../components/ui/primitives';

export function DataPipelinePage({
  onDataChanged,
  refreshKey,
}: {
  onDataChanged: () => void;
  refreshKey: number;
}) {
  const { status, loading, error, reload } = usePipelineStatus(refreshKey);
  const [busyAction, setBusyAction] = useState<string | null>(null);
  const [actionMsg, setActionMsg] = useState<string | null>(null);

  const runAction = async (kind: 'sync' | 'reprocess' | 'retrain') => {
    setBusyAction(kind);
    setActionMsg(null);
    try {
      if (kind === 'sync') {
        await api.syncDataset(true);
        setActionMsg('Default dataset synced, validated, RFM recalculated, and churn model retrained.');
      } else if (kind === 'reprocess') {
        await api.reprocessData(false);
        setActionMsg('RFM scores and churn predictions refreshed from persisted database records.');
      } else {
        await api.retrainModel();
        setActionMsg('ML models retrained on latest leakage-free historical window.');
      }
      await reload();
      onDataChanged();
    } catch (err) {
      setActionMsg(`Action failed: ${err instanceof Error ? err.message : 'Unknown error'}`);
    } finally {
      setBusyAction(null);
    }
  };

  if (loading && !status) return <LoadingState label="Inspecting data quality & pipeline health..." />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!status) return null;

  const dq = status.data_quality;
  const ms = status.model_status;

  return (
    <div className="space-y-5">
      {/* Health Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-4">
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Pipeline Status</span>
            <Activity className="h-4 w-4 text-emerald-500" />
          </div>
          <p className="mt-2 text-xl font-bold capitalize text-slate-900">{status.status}</p>
          <p className="mt-0.5 text-[11px] text-slate-400">Engine: {status.database_engine.toUpperCase()}</p>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Data Quality Score</span>
            <CheckCircle2 className="h-4 w-4 text-indigo-500" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-900 tabular-nums">{dq.quality_score.toFixed(1)} / 100</p>
          <p className="mt-0.5 text-[11px] text-slate-400">
            {dq.duplicate_records} DB duplicates · {dq.invalid_records} invalid amounts
          </p>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>Persisted Records</span>
            <Database className="h-4 w-4 text-sky-500" />
          </div>
          <p className="mt-2 text-xl font-bold text-slate-900 tabular-nums">{dq.total_records.toLocaleString()}</p>
          <p className="mt-0.5 text-[11px] text-slate-400">
            {dq.total_customers.toLocaleString()} customers ({dq.date_range.start} → {dq.date_range.end})
          </p>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span>ML Model Registry</span>
            <Sparkles className="h-4 w-4 text-violet-500" />
          </div>
          <p className="mt-2 text-lg font-bold text-slate-900">{ms.model_name || 'Untrained'}</p>
          <p className="mt-0.5 text-[11px] text-slate-400 tabular-nums">
            AUC: {ms.metrics?.roc_auc?.toFixed(4) ?? '—'} · {ms.model_version || '—'}
          </p>
        </Card>
      </div>

      {/* Action Buttons */}
      <Card className="p-5">
        <SectionHeader
          title="Pipeline Orchestration Controls"
          subtitle="Sync datasets, recompute analytics, or retrain the churn classifier with one click"
        />
        <div className="flex flex-wrap gap-3">
          <button
            onClick={() => runAction('sync')}
            disabled={busyAction !== null}
            className="inline-flex items-center gap-2 rounded-xl bg-slate-900 px-4 py-2 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-60"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${busyAction === 'sync' ? 'animate-spin' : ''}`} />
            {busyAction === 'sync' ? 'Syncing...' : 'Refresh Default Dataset'}
          </button>
          <button
            onClick={() => runAction('reprocess')}
            disabled={busyAction !== null}
            className="inline-flex items-center gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            <Server className={`h-3.5 w-3.5 ${busyAction === 'reprocess' ? 'animate-spin' : ''}`} />
            {busyAction === 'reprocess' ? 'Reprocessing...' : 'Reprocess RFM & Scores'}
          </button>
          <button
            onClick={() => runAction('retrain')}
            disabled={busyAction !== null}
            className="inline-flex items-center gap-2 rounded-xl bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Sparkles className={`h-3.5 w-3.5 ${busyAction === 'retrain' ? 'animate-spin' : ''}`} />
            {busyAction === 'retrain' ? 'Retraining...' : 'Retrain Churn Model'}
          </button>
        </div>
        {actionMsg && (
          <div className="mt-3 rounded-xl border border-indigo-100 bg-indigo-50 px-4 py-2.5 text-xs text-indigo-800">
            {actionMsg}
          </div>
        )}
      </Card>

      {/* File Uploader */}
      <FileUploader
        onSuccess={() => {
          reload();
          onDataChanged();
        }}
      />

      {/* Null Rates & BigQuery Connector */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card className="p-5">
          <SectionHeader title="Column Null & Validity Audit" subtitle="Real-time SQL checks across persisted tables" />
          <div className="space-y-3">
            {Object.entries(dq.null_rates).map(([col, pct]) => (
              <div key={col}>
                <div className="flex justify-between text-xs">
                  <span className="font-mono text-slate-700">{col}</span>
                  <span className={`font-semibold tabular-nums ${pct === 0 ? 'text-emerald-600' : 'text-amber-600'}`}>
                    {pct.toFixed(2)}%
                  </span>
                </div>
                <div className="mt-1 h-1.5 w-full rounded-full bg-slate-100">
                  <div
                    className={`h-full rounded-full ${pct === 0 ? 'bg-emerald-500' : 'bg-amber-500'}`}
                    style={{ width: `${Math.max(2, Math.min(100, pct))}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </Card>

        <Card className="p-5">
          <SectionHeader title="Warehouse Connector (BigQuery)" subtitle="Optional cloud ingestion configuration" />
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
            <div className="mb-2 flex items-center justify-between">
              <span className="font-semibold text-slate-900">Google BigQuery Sync</span>
              <Badge
                className={
                  status.bigquery_connector.configured
                    ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                    : 'bg-slate-200 text-slate-700'
                }
              >
                {status.bigquery_connector.configured ? 'Configured' : 'Standby'}
              </Badge>
            </div>
            <p className="leading-relaxed">{status.bigquery_connector.note}</p>
          </div>
        </Card>
      </div>

      {/* Ingestion Logs */}
      <Card className="overflow-hidden">
        <div className="border-b border-slate-100 px-5 py-4">
          <h3 className="text-base font-semibold text-slate-900">Recent Ingestion Logs</h3>
          <p className="text-xs text-slate-500">Audit trail of CSV/Excel/Parquet uploads, duplicates removed, and validation errors</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Source</th>
                <th className="px-4 py-2.5">Type</th>
                <th className="px-4 py-2.5">Status</th>
                <th className="px-4 py-2.5 text-right">Total</th>
                <th className="px-4 py-2.5 text-right">Accepted</th>
                <th className="px-4 py-2.5 text-right">Dupes</th>
                <th className="px-4 py-2.5 text-right">Invalid</th>
                <th className="px-4 py-2.5">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {dq.ingestion_logs.map((log) => (
                <tr key={log.id}>
                  <td className="px-4 py-2.5 font-medium text-slate-900">{log.source_name}</td>
                  <td className="px-4 py-2.5 uppercase text-slate-500">{log.source_type}</td>
                  <td className="px-4 py-2.5">
                    <Badge
                      className={
                        log.status === 'success'
                          ? 'bg-emerald-50 text-emerald-700 border border-emerald-200'
                          : 'bg-rose-50 text-rose-700 border border-rose-200'
                      }
                    >
                      {log.status}
                    </Badge>
                  </td>
                  <td className="px-4 py-2.5 text-right tabular-nums">{log.total_rows.toLocaleString()}</td>
                  <td className="px-4 py-2.5 text-right font-semibold tabular-nums text-emerald-700">
                    {log.accepted_rows.toLocaleString()}
                  </td>
                  <td className="px-4 py-2.5 text-right tabular-nums text-amber-700">{log.duplicate_rows}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums text-rose-700">{log.invalid_rows}</td>
                  <td className="px-4 py-2.5 text-slate-400 tabular-nums">
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

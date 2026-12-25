import React, { useState } from 'react';
import { BrainCircuit, Play, RefreshCw } from 'lucide-react';
import { api } from '../services/api';
import { useChurn } from '../hooks/useData';
import { ModelComparisonChart } from '../charts/ModelComparisonChart';
import { ShapImportanceChart } from '../charts/ShapImportanceChart';
import { Badge, Card, ErrorState, LoadingState, SectionHeader, formatCurrency, riskBadgeClass } from '../components/ui/primitives';

export function ChurnModelPage({
  onSelectCustomer,
  onModelRetrained,
  refreshKey,
}: {
  onSelectCustomer: (id: string) => void;
  onModelRetrained: () => void;
  refreshKey: number;
}) {
  const { metrics, importance, predictions, loading, error, reload } = useChurn(refreshKey);
  const [retraining, setRetraining] = useState(false);
  const [retrainMsg, setRetrainMsg] = useState<string | null>(null);

  // Interactive What-If single-customer predictor
  const [whatIf, setWhatIf] = useState({
    recency: 75,
    frequency: 5,
    monetary: 480,
    avg_order_value: 96,
    tenure_days: 260,
    avg_gap_days: 40,
    gap_trend_ratio: 1.88,
    orders_last_90d: 1,
    spend_last_90d: 96,
    avg_discount_pct: 10,
    return_rate: 0.08,
    support_tickets: 1,
    satisfaction_score: 3.4,
    email_opt_in: 1,
    category_diversity: 2,
  });
  const [predOut, setPredOut] = useState<{
    probability: number;
    risk_category: string;
    expected_loss_note: string;
  } | null>(null);

  const handleRetrain = async () => {
    setRetraining(true);
    setRetrainMsg(null);
    try {
      const res = await api.retrainModel();
      setRetrainMsg(`Retrained! Active model: ${res.best_model} (${res.model_version}) · Scored ${res.customers_scored.toLocaleString()} customers.`);
      await reload();
      onModelRetrained();
    } catch (err) {
      setRetrainMsg(`Error: ${err instanceof Error ? err.message : 'Retrain failed'}`);
    } finally {
      setRetraining(false);
    }
  };

  const handlePredict = async () => {
    try {
      const res = await api.predictCustomer({
        ...whatIf,
        gap_trend_ratio: whatIf.recency / Math.max(whatIf.avg_gap_days, 1),
      });
      setPredOut(res);
    } catch {
      // ignore
    }
  };

  if (loading && !metrics) return <LoadingState label="Loading ML model metrics & SHAP explanations..." />;
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (!metrics) return null;

  const bm = metrics.best_metrics;
  const cm = bm.confusion_matrix || [[0, 0], [0, 0]];

  return (
    <div className="space-y-5">
      {/* Best Model Banner */}
      <Card className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 p-6 text-white">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-xs font-medium text-indigo-300">
              <BrainCircuit className="h-4 w-4" />
              Leakage-Free Temporal Cutoff Model · Observation Date: {metrics.observation_date}
            </div>
            <h3 className="mt-1 text-2xl font-bold tracking-tight">
              {metrics.model_name} <span className="text-sm font-normal text-slate-400">({metrics.model_version})</span>
            </h3>
            <p className="mt-1 text-xs text-slate-300">
              Trained on {metrics.train_samples.toLocaleString()} accounts · Held-out test set: {metrics.test_samples.toLocaleString()} accounts · {metrics.horizon_days}-day churn horizon
            </p>
          </div>
          <button
            onClick={handleRetrain}
            disabled={retraining}
            className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-4 py-2.5 text-xs font-bold text-slate-950 shadow-lg transition hover:bg-emerald-400 disabled:opacity-60"
          >
            <RefreshCw className={`h-4 w-4 ${retraining ? 'animate-spin' : ''}`} />
            {retraining ? 'Training 3 Models...' : 'Retrain All Models'}
          </button>
        </div>

        {retrainMsg && (
          <div className="mt-4 rounded-xl bg-white/10 px-4 py-2 text-xs text-emerald-200">{retrainMsg}</div>
        )}

        <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-5">
          {[
            { label: 'ROC-AUC', val: bm.roc_auc.toFixed(4), accent: 'text-emerald-400' },
            { label: 'Accuracy', val: `${(bm.accuracy * 100).toFixed(1)}%` },
            { label: 'Precision', val: `${(bm.precision * 100).toFixed(1)}%` },
            { label: 'Recall', val: `${(bm.recall * 100).toFixed(1)}%` },
            { label: 'F1 Score', val: `${(bm.f1 * 100).toFixed(1)}%` },
          ].map((m) => (
            <div key={m.label} className="rounded-xl bg-white/10 px-3.5 py-3 backdrop-blur-sm">
              <p className="text-[11px] font-medium text-slate-300">{m.label}</p>
              <p className={`mt-1 text-xl font-bold tabular-nums ${m.accent || 'text-white'}`}>{m.val}</p>
            </div>
          ))}
        </div>
      </Card>

      {/* Comparison & ROC */}
      <ModelComparisonChart comparison={metrics.model_comparison} bestModel={metrics.model_name} />

      {/* SHAP + Confusion Matrix + What-If Predictor */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <div className="xl:col-span-7">
          {importance && (
            <ShapImportanceChart
              features={importance.features}
              shapAvailable={importance.shap_available}
              method={importance.method}
            />
          )}
        </div>

        <div className="space-y-5 xl:col-span-5">
          {/* Confusion Matrix */}
          <Card className="p-5">
            <SectionHeader title="Test Set Confusion Matrix" subtitle="Threshold 0.50 on held-out evaluation split" />
            <div className="grid grid-cols-2 gap-2 text-center text-xs">
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3">
                <p className="text-[10px] font-medium text-emerald-700">True Negative (Retained)</p>
                <p className="mt-1 text-xl font-bold text-emerald-900 tabular-nums">{cm[0]?.[0] ?? 0}</p>
              </div>
              <div className="rounded-xl border border-amber-200 bg-amber-50 p-3">
                <p className="text-[10px] font-medium text-amber-700">False Positive</p>
                <p className="mt-1 text-xl font-bold text-amber-900 tabular-nums">{cm[0]?.[1] ?? 0}</p>
              </div>
              <div className="rounded-xl border border-orange-200 bg-orange-50 p-3">
                <p className="text-[10px] font-medium text-orange-700">False Negative</p>
                <p className="mt-1 text-xl font-bold text-orange-900 tabular-nums">{cm[1]?.[0] ?? 0}</p>
              </div>
              <div className="rounded-xl border border-indigo-200 bg-indigo-50 p-3">
                <p className="text-[10px] font-medium text-indigo-700">True Positive (Churned)</p>
                <p className="mt-1 text-xl font-bold text-indigo-900 tabular-nums">{cm[1]?.[1] ?? 0}</p>
              </div>
            </div>
          </Card>

          {/* Single Customer What-If Scorer */}
          <Card className="p-5">
            <SectionHeader title="Live Churn Predictor" subtitle="Score a hypothetical customer profile" />
            <div className="grid grid-cols-2 gap-2.5 text-xs">
              {[
                { key: 'recency', label: 'Recency (days)' },
                { key: 'frequency', label: 'Total Orders' },
                { key: 'monetary', label: 'Lifetime Spend ($)' },
                { key: 'orders_last_90d', label: 'Orders (Last 90d)' },
                { key: 'support_tickets', label: 'Support Tickets' },
                { key: 'satisfaction_score', label: 'CSAT (1-5)' },
              ].map((f) => (
                <label key={f.key} className="block">
                  <span className="text-[11px] text-slate-500">{f.label}</span>
                  <input
                    type="number"
                    step={f.key === 'satisfaction_score' ? 0.1 : 1}
                    value={whatIf[f.key as keyof typeof whatIf]}
                    onChange={(e) => setWhatIf({ ...whatIf, [f.key]: Number(e.target.value) })}
                    className="mt-0.5 w-full rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-800 outline-none focus:border-indigo-500"
                  />
                </label>
              ))}
            </div>
            <button
              onClick={handlePredict}
              className="mt-3 inline-flex w-full items-center justify-center gap-1.5 rounded-xl bg-indigo-600 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
            >
              <Play className="h-3.5 w-3.5" /> Predict Churn Risk
            </button>
            {predOut && (
              <div className="mt-3 flex items-center justify-between rounded-xl border border-slate-200 bg-slate-50 p-3">
                <div>
                  <p className="text-xs font-semibold text-slate-900">
                    Probability: <span className="text-base tabular-nums">{(predOut.probability * 100).toFixed(1)}%</span>
                  </p>
                  <p className="text-[11px] text-slate-500">{predOut.expected_loss_note}</p>
                </div>
                <Badge className={riskBadgeClass(predOut.risk_category)}>{predOut.risk_category}</Badge>
              </div>
            )}
          </Card>
        </div>
      </div>

      {/* Batch Prediction Grid */}
      <Card className="overflow-hidden">
        <div className="border-b border-slate-100 px-5 py-4">
          <h3 className="text-base font-semibold text-slate-900">Batch Predictions — Top 15 Highest-Risk Customers</h3>
          <p className="text-xs text-slate-500">Click any row to open individual SHAP attribution breakdown</p>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Customer ID</th>
                <th className="px-4 py-2.5">Segment</th>
                <th className="px-4 py-2.5 text-right">Recency</th>
                <th className="px-4 py-2.5 text-right">Orders</th>
                <th className="px-4 py-2.5 text-right">Spend</th>
                <th className="px-4 py-2.5 text-right">Churn Prob.</th>
                <th className="px-4 py-2.5 text-right">Rev. at Risk</th>
                <th className="px-4 py-2.5">Risk Tier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {predictions.map((p) => (
                <tr key={p.customer_id} onClick={() => onSelectCustomer(p.customer_id)} className="cursor-pointer hover:bg-indigo-50/40">
                  <td className="px-4 py-2.5 font-semibold text-indigo-700">{p.customer_id}</td>
                  <td className="px-4 py-2.5 text-slate-700">{p.segment}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums text-slate-600">{p.recency}d</td>
                  <td className="px-4 py-2.5 text-right tabular-nums text-slate-600">{p.frequency}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums text-slate-700">{formatCurrency(p.monetary)}</td>
                  <td className="px-4 py-2.5 text-right font-bold tabular-nums text-rose-600">
                    {(p.churn_probability * 100).toFixed(1)}%
                  </td>
                  <td className="px-4 py-2.5 text-right font-semibold tabular-nums text-slate-900">
                    {formatCurrency(p.revenue_at_risk)}
                  </td>
                  <td className="px-4 py-2.5">
                    <Badge className={riskBadgeClass(p.risk_category)}>{p.risk_category}</Badge>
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

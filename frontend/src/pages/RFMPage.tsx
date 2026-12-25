import React from 'react';
import type { GlobalFilters } from '../types';
import { useRFM } from '../hooks/useData';
import { RFMMatrixChart } from '../charts/RFMMatrixChart';
import { Card, ErrorState, LoadingState, SectionHeader, formatCurrency } from '../components/ui/primitives';

export function RFMPage({
  filters,
  onFilterSegment,
  refreshKey,
}: {
  filters: GlobalFilters;
  onFilterSegment: (segment: string) => void;
  refreshKey: number;
}) {
  const { data, loading, error } = useRFM(filters, refreshKey);

  if (loading && !data) return <LoadingState label="Calculating RFM segments..." />;
  if (error) return <ErrorState message={error} />;
  if (!data) return null;

  const maxCellCount = Math.max(...data.matrix.map((c) => c.count), 1);

  return (
    <div className="space-y-5">
      <RFMMatrixChart segments={data.segments} />

      {/* Interactive 5x5 R x F Heatmap */}
      <Card className="p-5">
        <SectionHeader
          title="Recency × Frequency 5×5 Heatmap"
          subtitle="Darker cells hold more customers; hover any cell to inspect average monetary value and churn risk"
        />
        <div className="overflow-x-auto">
          <div className="min-w-[560px]">
            <div className="mb-1 grid grid-cols-[72px_repeat(5,1fr)] gap-2 text-center text-[11px] font-semibold text-slate-500">
              <div />
              {[1, 2, 3, 4, 5].map((f) => (
                <div key={f}>Freq Score {f}</div>
              ))}
            </div>
            {[5, 4, 3, 2, 1].map((r) => (
              <div key={r} className="mb-2 grid grid-cols-[72px_repeat(5,1fr)] gap-2">
                <div className="flex items-center justify-end pr-2 text-[11px] font-semibold text-slate-500">
                  Recency {r}
                </div>
                {[1, 2, 3, 4, 5].map((f) => {
                  const cell = data.matrix.find((c) => c.r_score === r && c.f_score === f);
                  const count = cell?.count ?? 0;
                  const intensity = count / maxCellCount;
                  const bgAlpha = 0.08 + intensity * 0.82;
                  const lightText = intensity > 0.45;
                  return (
                    <div
                      key={`${r}-${f}`}
                      title={`R${r} F${f} (${cell?.segment}) — ${count} customers | Avg spend ${formatCurrency(cell?.avg_monetary ?? 0)} | Avg churn ${((cell?.avg_churn_prob ?? 0) * 100).toFixed(1)}%`}
                      style={{ backgroundColor: `rgba(79, 70, 229, ${bgAlpha})` }}
                      className={`rounded-xl p-2.5 text-center transition hover:scale-[1.02] ${
                        lightText ? 'text-white' : 'text-slate-900'
                      }`}
                    >
                      <div className="text-sm font-bold tabular-nums">{count.toLocaleString()}</div>
                      <div className={`truncate text-[10px] ${lightText ? 'text-indigo-100' : 'text-slate-600'}`}>
                        {cell?.segment}
                      </div>
                      <div className={`mt-0.5 text-[10px] tabular-nums ${lightText ? 'text-white/90' : 'text-slate-500'}`}>
                        {formatCurrency(cell?.avg_monetary ?? 0, true)} avg
                      </div>
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        </div>
      </Card>

      {/* Segment Cards */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {data.segments.map((seg) => (
          <Card key={seg.segment} className="flex flex-col justify-between p-4 transition hover:border-indigo-200 hover:shadow-md">
            <div>
              <div className="flex items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="h-3 w-3 rounded-full" style={{ backgroundColor: seg.color }} />
                  <h4 className="text-sm font-bold text-slate-900">{seg.segment}</h4>
                </div>
                <span className="rounded-full bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-700 tabular-nums">
                  {seg.customer_pct}%
                </span>
              </div>
              <p className="mt-1.5 text-xs text-slate-500">{seg.description}</p>
              <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                <div className="rounded-lg bg-slate-50 px-2.5 py-2">
                  <span className="text-[10px] text-slate-400">Customers</span>
                  <p className="font-bold text-slate-900 tabular-nums">{seg.customer_count.toLocaleString()}</p>
                </div>
                <div className="rounded-lg bg-slate-50 px-2.5 py-2">
                  <span className="text-[10px] text-slate-400">Total Revenue</span>
                  <p className="font-bold text-slate-900 tabular-nums">{formatCurrency(seg.total_revenue, true)}</p>
                </div>
                <div className="rounded-lg bg-slate-50 px-2.5 py-2">
                  <span className="text-[10px] text-slate-400">Avg Recency</span>
                  <p className="font-bold text-slate-800 tabular-nums">{seg.avg_recency}d</p>
                </div>
                <div className="rounded-lg bg-slate-50 px-2.5 py-2">
                  <span className="text-[10px] text-slate-400">Avg Churn Risk</span>
                  <p className="font-bold text-rose-600 tabular-nums">{(seg.avg_churn_prob * 100).toFixed(1)}%</p>
                </div>
              </div>
            </div>
            <button
              onClick={() => onFilterSegment(seg.segment)}
              className="mt-3 w-full rounded-lg border border-slate-200 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-50"
            >
              Inspect {seg.segment} Customers
            </button>
          </Card>
        ))}
      </div>
    </div>
  );
}

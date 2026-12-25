import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ArrowRight } from 'lucide-react';
import type { DashboardOverview } from '../types';
import { KPICard } from '../components/kpi-card/KPICard';
import { RevenueTrendChart } from '../charts/RevenueTrendChart';
import { ChurnRiskChart } from '../charts/ChurnRiskChart';
import { Badge, Card, ErrorState, LoadingState, SectionHeader, formatCurrency, riskBadgeClass } from '../components/ui/primitives';

export function OverviewPage({
  data,
  loading,
  error,
  onRetry,
  onSelectCustomer,
  onNavigate,
}: {
  data: DashboardOverview | null;
  loading: boolean;
  error: string | null;
  onRetry: () => void;
  onSelectCustomer: (id: string) => void;
  onNavigate: (tab: 'customers' | 'recommendations') => void;
}) {
  if (loading && !data) return <LoadingState label="Computing executive KPIs..." />;
  if (error) return <ErrorState message={error} onRetry={onRetry} />;
  if (!data) return null;

  return (
    <div className="space-y-5">
      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {data.kpis.map((item, idx) => (
          <KPICard key={item.label} item={item} index={idx} />
        ))}
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <div className="xl:col-span-7">
          <RevenueTrendChart data={data.monthly_trend} />
        </div>
        <div className="xl:col-span-5">
          <ChurnRiskChart
            distribution={data.risk_distribution}
            histogram={data.probability_histogram}
          />
        </div>
      </div>

      {/* Category & Channel Row */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card className="p-5">
          <SectionHeader
            title="Revenue by Product Category"
            subtitle="Top performing categories in filtered customer cohort"
          />
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.category_breakdown} layout="vertical" margin={{ top: 4, right: 20, left: 16, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                <XAxis
                  type="number"
                  tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis type="category" dataKey="category" width={125} tick={{ fontSize: 11, fill: '#334155' }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{ borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 12 }}
                  formatter={(v: number) => [formatCurrency(v), 'Revenue']}
                />
                <Bar dataKey="revenue" fill="#4f46e5" radius={[0, 6, 6, 0]} barSize={16} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="p-5">
          <SectionHeader
            title="Churn Rate by Acquisition Channel"
            subtitle="Average predicted churn propensity by marketing source"
          />
          <div className="h-60 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.channel_breakdown} margin={{ top: 8, right: 12, left: -12, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="channel" tick={{ fontSize: 10.5, fill: '#475569' }} axisLine={false} tickLine={false} />
                <YAxis tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{ borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 12 }}
                  formatter={(v: number, name: string) =>
                    name === 'Churn Rate' ? [`${v.toFixed(1)}%`, name] : [v.toLocaleString(), name]
                  }
                />
                <Bar dataKey="churn_rate" name="Churn Rate" fill="#f97316" radius={[6, 6, 0, 0]} barSize={30} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Top At-Risk Customers */}
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
          <div>
            <h3 className="text-base font-semibold text-slate-900">Top 10 High-Value Customers at Risk</h3>
            <p className="text-xs text-slate-500">Prioritized by Revenue at Risk (Estimated 12m CLV × Churn Probability)</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={() => onNavigate('recommendations')}
              className="inline-flex items-center gap-1 rounded-lg bg-indigo-50 px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-100"
            >
              Simulate Rescue ROI <ArrowRight className="h-3.5 w-3.5" />
            </button>
            <button
              onClick={() => onNavigate('customers')}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              Explore All
            </button>
          </div>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50/70 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-4 py-2.5">Customer</th>
                <th className="px-4 py-2.5">Segment</th>
                <th className="px-4 py-2.5">Category</th>
                <th className="px-4 py-2.5 text-right">Recency</th>
                <th className="px-4 py-2.5 text-right">Spend</th>
                <th className="px-4 py-2.5 text-right">Churn Prob.</th>
                <th className="px-4 py-2.5 text-right">Rev. at Risk</th>
                <th className="px-4 py-2.5">Tier</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.top_at_risk.map((c) => (
                <tr
                  key={c.customer_id}
                  onClick={() => onSelectCustomer(c.customer_id)}
                  className="cursor-pointer hover:bg-indigo-50/40"
                >
                  <td className="px-4 py-2.5 font-semibold text-indigo-700">{c.customer_id}</td>
                  <td className="px-4 py-2.5 text-slate-700">{c.segment}</td>
                  <td className="px-4 py-2.5 text-slate-500">{c.preferred_category}</td>
                  <td className="px-4 py-2.5 text-right tabular-nums text-slate-600">{c.recency}d</td>
                  <td className="px-4 py-2.5 text-right tabular-nums text-slate-700">{formatCurrency(c.monetary)}</td>
                  <td className="px-4 py-2.5 text-right font-semibold tabular-nums text-rose-600">
                    {(c.churn_probability * 100).toFixed(1)}%
                  </td>
                  <td className="px-4 py-2.5 text-right font-bold tabular-nums text-slate-900">
                    {formatCurrency(c.revenue_at_risk)}
                  </td>
                  <td className="px-4 py-2.5">
                    <Badge className={riskBadgeClass(c.risk_category)}>{c.risk_category}</Badge>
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

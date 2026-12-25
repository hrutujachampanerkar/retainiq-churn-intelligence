import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { RiskDistributionItem } from '../types';
import { Card, SectionHeader, formatCurrency, riskColor } from '../components/ui/primitives';

export function ChurnRiskChart({
  distribution,
  histogram,
}: {
  distribution: RiskDistributionItem[];
  histogram?: { bucket: string; count: number; midpoint: number }[];
}) {
  const totalRiskRev = distribution
    .filter((d) => d.risk_category === 'High' || d.risk_category === 'Critical')
    .reduce((acc, d) => acc + d.revenue_at_risk, 0);

  return (
    <Card className="p-5">
      <SectionHeader
        title="Churn Risk Distribution"
        subtitle="Customer count & exposed revenue by risk threshold"
      />

      <div className="grid grid-cols-1 items-center gap-4 md:grid-cols-2">
        <div className="relative h-56 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={distribution}
                dataKey="customer_count"
                nameKey="risk_category"
                cx="50%"
                cy="50%"
                innerRadius={56}
                outerRadius={84}
                paddingAngle={2.5}
              >
                {distribution.map((entry) => (
                  <Cell key={entry.risk_category} fill={riskColor(entry.risk_category)} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }}
                formatter={(val: number, name: string) => [`${val.toLocaleString()} customers`, `${name} Risk`]}
              />
            </PieChart>
          </ResponsiveContainer>
          <div className="pointer-events-none absolute inset-0 flex flex-col items-center justify-center">
            <span className="text-[10px] font-medium uppercase tracking-wider text-slate-400">Exposed CLV</span>
            <span className="text-base font-bold text-rose-600 tabular-nums">{formatCurrency(totalRiskRev, true)}</span>
          </div>
        </div>

        <div className="space-y-2.5">
          {distribution.map((item) => (
            <div key={item.risk_category} className="rounded-xl border border-slate-100 bg-slate-50/70 px-3 py-2">
              <div className="flex items-center justify-between text-xs">
                <div className="flex items-center gap-2">
                  <span
                    className="h-2.5 w-2.5 rounded-full"
                    style={{ backgroundColor: riskColor(item.risk_category) }}
                  />
                  <span className="font-semibold text-slate-800">{item.risk_category}</span>
                </div>
                <span className="font-semibold text-slate-900 tabular-nums">
                  {item.customer_count.toLocaleString()} <span className="font-normal text-slate-400">({item.pct}%)</span>
                </span>
              </div>
              <div className="mt-1 flex items-center justify-between text-[11px] text-slate-500 tabular-nums">
                <span>Rev. at risk</span>
                <span className="font-medium text-slate-700">{formatCurrency(item.revenue_at_risk, true)}</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {histogram && histogram.length > 0 && (
        <div className="mt-5 border-t border-slate-100 pt-4">
          <p className="mb-2 text-xs font-medium text-slate-500">Churn Probability Histogram</p>
          <div className="h-32 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={histogram} margin={{ top: 4, right: 4, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                <XAxis dataKey="bucket" tick={{ fontSize: 10, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <YAxis tick={{ fontSize: 10, fill: '#64748b' }} axisLine={false} tickLine={false} />
                <Tooltip
                  contentStyle={{ borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 11 }}
                  formatter={(v: number) => [`${v.toLocaleString()} customers`, 'Count']}
                />
                <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                  {histogram.map((b) => (
                    <Cell
                      key={b.bucket}
                      fill={b.midpoint > 0.8 ? '#ef4444' : b.midpoint >= 0.6 ? '#f97316' : b.midpoint >= 0.3 ? '#f59e0b' : '#10b981'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}
    </Card>
  );
}

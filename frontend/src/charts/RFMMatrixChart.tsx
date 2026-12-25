import React from 'react';
import {
  Bar,
  CartesianGrid,
  Cell,
  ComposedChart,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { RFMSegmentStat } from '../types';
import { Card, SectionHeader, formatCurrency } from '../components/ui/primitives';

export function RFMMatrixChart({ segments }: { segments: RFMSegmentStat[] }) {
  return (
    <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
      <Card className="p-5 xl:col-span-2">
        <SectionHeader
          title="RFM Segments: Customer Count & Total Revenue"
          subtitle="Percentile-based scoring (1–5) mapped to actionable retention cohorts"
        />
        <div className="h-80 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={segments} margin={{ top: 8, right: 16, left: 4, bottom: 32 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
              <XAxis
                dataKey="segment"
                angle={-25}
                textAnchor="end"
                interval={0}
                tick={{ fontSize: 11, fill: '#475569' }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                yAxisId="left"
                tick={{ fontSize: 11, fill: '#64748b' }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                yAxisId="right"
                orientation="right"
                tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                tick={{ fontSize: 11, fill: '#64748b' }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }}
                formatter={(val: number, name: string) =>
                  name === 'Total Revenue' ? [formatCurrency(val), name] : [val.toLocaleString(), name]
                }
              />
              <Legend verticalAlign="top" height={32} wrapperStyle={{ fontSize: 12 }} />
              <Bar yAxisId="left" dataKey="customer_count" name="Customers" radius={[6, 6, 0, 0]} barSize={24}>
                {segments.map((s) => (
                  <Cell key={s.segment} fill={s.color} />
                ))}
              </Bar>
              <Bar yAxisId="right" dataKey="total_revenue" name="Total Revenue" fill="#1e293b" opacity={0.8} radius={[6, 6, 0, 0]} barSize={16} />
            </ComposedChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <Card className="p-5">
        <SectionHeader
          title="Segment Share"
          subtitle="Distribution of customer base"
        />
        <div className="h-60 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <PieChart>
              <Pie
                data={segments}
                dataKey="customer_count"
                nameKey="segment"
                cx="50%"
                cy="50%"
                innerRadius={48}
                outerRadius={82}
                paddingAngle={2}
              >
                {segments.map((s) => (
                  <Cell key={s.segment} fill={s.color} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }}
                formatter={(v: number, name: string) => [`${v.toLocaleString()} (${((v / Math.max(segments.reduce((a, b) => a + b.customer_count, 0), 1)) * 100).toFixed(1)}%)`, name]}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
        <div className="mt-2 grid grid-cols-2 gap-1.5 text-[11px]">
          {segments.slice(0, 8).map((s) => (
            <div key={s.segment} className="flex items-center gap-1.5 truncate text-slate-600">
              <span className="h-2 w-2 shrink-0 rounded-full" style={{ backgroundColor: s.color }} />
              <span className="truncate">{s.segment}</span>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

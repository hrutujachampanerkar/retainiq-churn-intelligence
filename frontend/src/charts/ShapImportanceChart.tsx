import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { FeatureImportanceItem } from '../types';
import { Badge, Card, SectionHeader } from '../components/ui/primitives';

export function ShapImportanceChart({
  features,
  shapAvailable,
  method,
}: {
  features: FeatureImportanceItem[];
  shapAvailable: boolean;
  method: string;
}) {
  const top = features.slice(0, 12).map((f) => ({
    ...f,
    pct: Number((f.importance * 100).toFixed(1)),
  }));

  return (
    <Card className="p-5">
      <SectionHeader
        title="Global Feature Importance (Explainable AI)"
        subtitle="Relative contribution of each behavioral signal to churn prediction"
        action={
          <Badge className="bg-indigo-50 text-indigo-700 border border-indigo-200">
            {shapAvailable ? 'SHAP Active' : `Method: ${method}`}
          </Badge>
        }
      />
      <div className="h-80 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={top} layout="vertical" margin={{ top: 4, right: 24, left: 16, bottom: 4 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
            <XAxis
              type="number"
              tickFormatter={(v) => `${v}%`}
              tick={{ fontSize: 11, fill: '#64748b' }}
              axisLine={false}
              tickLine={false}
            />
            <YAxis
              type="category"
              dataKey="label"
              width={175}
              tick={{ fontSize: 11, fill: '#334155' }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }}
              formatter={(v: number) => [`${v.toFixed(1)}% relative importance`, 'Weight']}
            />
            <Bar dataKey="pct" radius={[0, 6, 6, 0]} barSize={16}>
              {top.map((item, idx) => (
                <Cell key={item.feature} fill={idx < 3 ? '#4f46e5' : idx < 6 ? '#6366f1' : '#94a3b8'} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>
    </Card>
  );
}

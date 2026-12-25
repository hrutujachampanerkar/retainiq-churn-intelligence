import React from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import type { ModelMetricSet } from '../types';
import { Card, SectionHeader } from '../components/ui/primitives';

export function ModelComparisonChart({
  comparison,
  bestModel,
}: {
  comparison: Record<string, ModelMetricSet>;
  bestModel: string;
}) {
  const models = Object.entries(comparison);
  const barData = models.map(([name, m]) => ({
    name: name === bestModel ? `${name} ★` : name,
    'ROC-AUC': Number((m.roc_auc * 100).toFixed(1)),
    Precision: Number((m.precision * 100).toFixed(1)),
    Recall: Number((m.recall * 100).toFixed(1)),
    F1: Number((m.f1 * 100).toFixed(1)),
    Accuracy: Number((m.accuracy * 100).toFixed(1)),
  }));

  // Build aligned ROC points for best model vs diagonal
  const bestCurve = comparison[bestModel]?.roc_curve || [];
  const rocData = bestCurve.map((pt) => ({
    fpr: Number((pt.fpr * 100).toFixed(1)),
    tpr: Number((pt.tpr * 100).toFixed(1)),
    random: Number((pt.fpr * 100).toFixed(1)),
  }));

  return (
    <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
      <Card className="p-5">
        <SectionHeader
          title="Model Benchmark Comparison"
          subtitle="Held-out 20% test set evaluation (selected by ROC-AUC)"
        />
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={barData} margin={{ top: 8, right: 8, left: -12, bottom: 4 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
              <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#334155' }} axisLine={false} tickLine={false} />
              <YAxis domain={[0, 100]} tickFormatter={(v) => `${v}%`} tick={{ fontSize: 11, fill: '#64748b' }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }}
                formatter={(v: number) => [`${v}%`, '']}
              />
              <Legend wrapperStyle={{ fontSize: 11 }} />
              <Bar dataKey="ROC-AUC" fill="#4f46e5" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Precision" fill="#0ea5e9" radius={[4, 4, 0, 0]} />
              <Bar dataKey="Recall" fill="#f59e0b" radius={[4, 4, 0, 0]} />
              <Bar dataKey="F1" fill="#10b981" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </Card>

      <Card className="p-5">
        <SectionHeader
          title={`ROC Curve — ${bestModel}`}
          subtitle="True Positive Rate vs False Positive Rate compared to random baseline"
        />
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={rocData} margin={{ top: 8, right: 16, left: -12, bottom: 16 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis
                dataKey="fpr"
                type="number"
                domain={[0, 100]}
                tickFormatter={(v) => `${v}%`}
                label={{ value: 'False Positive Rate', position: 'insideBottom', offset: -8, fontSize: 11, fill: '#64748b' }}
                tick={{ fontSize: 11, fill: '#64748b' }}
              />
              <YAxis
                domain={[0, 100]}
                tickFormatter={(v) => `${v}%`}
                tick={{ fontSize: 11, fill: '#64748b' }}
              />
              <Tooltip
                contentStyle={{ borderRadius: 12, border: '1px solid #e2e8f0', fontSize: 12 }}
                formatter={(v: number, name: string) => [`${v}%`, name]}
              />
              <Legend verticalAlign="top" height={28} wrapperStyle={{ fontSize: 11 }} />
              <Line type="monotone" dataKey="tpr" name={`${bestModel} (AUC ${(comparison[bestModel]?.roc_auc ?? 0).toFixed(3)})`} stroke="#4f46e5" strokeWidth={2.5} dot={false} />
              <Line type="monotone" dataKey="random" name="Random Baseline (0.500)" stroke="#94a3b8" strokeDasharray="5 5" strokeWidth={1.5} dot={false} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </Card>
    </div>
  );
}

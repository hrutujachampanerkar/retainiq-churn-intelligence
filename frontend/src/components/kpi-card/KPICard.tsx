import React from 'react';
import { Area, AreaChart, ResponsiveContainer } from 'recharts';
import { ArrowDownRight, ArrowUpRight } from 'lucide-react';
import type { KPIItem } from '../../types';

export function KPICard({ item, index }: { item: KPIItem; index: number }) {
  const sparkData = item.trend.map((v, idx) => ({ idx, v }));
  const isPositive = item.delta >= 0;
  const isGood =
    item.good_direction === 'up' ? isPositive : item.label.includes('Churn') || item.label.includes('Risk') ? false : !isPositive;

  const strokeColors = ['#4f46e5', '#ef4444', '#10b981', '#0ea5e9', '#8b5cf6', '#f97316'];
  const stroke = strokeColors[index % strokeColors.length];
  const gradId = `kpi-grad-${index}`;

  return (
    <div className="group rounded-2xl border border-slate-200/80 bg-white p-4 shadow-[0_1px_3px_rgba(15,23,42,0.04)] transition-all duration-150 hover:border-slate-300 hover:shadow-md">
      <div className="flex items-start justify-between gap-2">
        <span className="text-xs font-medium text-slate-500">{item.label}</span>
        <span
          className={`inline-flex items-center gap-0.5 rounded-full px-2 py-0.5 text-[11px] font-semibold tabular-nums ${
            isGood
              ? 'bg-emerald-50 text-emerald-700'
              : item.delta === 0
              ? 'bg-slate-100 text-slate-600'
              : 'bg-rose-50 text-rose-700'
          }`}
        >
          {isPositive ? <ArrowUpRight className="h-3 w-3" /> : <ArrowDownRight className="h-3 w-3" />}
          {Math.abs(item.delta).toFixed(1)}%
        </span>
      </div>

      <div className="mt-2 flex items-end justify-between gap-3">
        <div>
          <p className="text-2xl font-bold tracking-tight text-slate-900 tabular-nums">{item.formatted}</p>
          <p className="mt-0.5 text-[11px] text-slate-400">{item.delta_label}</p>
        </div>

        <div className="h-10 w-24 shrink-0">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={sparkData} margin={{ top: 2, right: 0, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={stroke} stopOpacity={0.28} />
                  <stop offset="95%" stopColor={stroke} stopOpacity={0} />
                </linearGradient>
              </defs>
              <Area
                type="monotone"
                dataKey="v"
                stroke={stroke}
                strokeWidth={2}
                fill={`url(#${gradId})`}
                dot={false}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}

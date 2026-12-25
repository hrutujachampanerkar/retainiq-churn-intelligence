import React, { useMemo, useState } from 'react';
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
import { Calculator, TrendingUp } from 'lucide-react';
import type { SimulatorInput } from '../../types';
import { Card, SectionHeader, formatCurrency } from '../ui/primitives';

const PRESETS: Record<string, { label: string; values: SimulatorInput }> = {
  conservative: {
    label: 'Conservative',
    values: {
      num_targeted: 400,
      response_rate: 18,
      retention_rate: 32,
      avg_customer_value: 520,
      discount_pct: 10,
      campaign_cost_per_customer: 6,
    },
  },
  balanced: {
    label: 'Balanced',
    values: {
      num_targeted: 800,
      response_rate: 28,
      retention_rate: 45,
      avg_customer_value: 680,
      discount_pct: 12,
      campaign_cost_per_customer: 8.5,
    },
  },
  aggressive: {
    label: 'VIP Rescue',
    values: {
      num_targeted: 1200,
      response_rate: 35,
      retention_rate: 52,
      avg_customer_value: 950,
      discount_pct: 18,
      campaign_cost_per_customer: 15,
    },
  },
};

export function FinancialSimulator({ defaultCustomers = 800, defaultClv = 680 }: { defaultCustomers?: number; defaultClv?: number }) {
  const [params, setParams] = useState<SimulatorInput>({
    num_targeted: Math.max(50, Math.min(5000, Math.round(defaultCustomers))),
    response_rate: 28,
    retention_rate: 45,
    avg_customer_value: Math.max(100, Math.round(defaultClv)),
    discount_pct: 12,
    campaign_cost_per_customer: 8.5,
  });

  // Instant 60fps reactive calculation mirroring backend /api/recommendations/simulate formula
  const out = useMemo(() => {
    const responded = params.num_targeted * (params.response_rate / 100);
    const retained = responded * (params.retention_rate / 100);
    const grossRecovered = retained * params.avg_customer_value;
    const discountCost = grossRecovered * (params.discount_pct / 100);
    const campaignCost = params.num_targeted * params.campaign_cost_per_customer;
    const totalCost = campaignCost + discountCost;
    const netBenefit = grossRecovered - totalCost;
    const roiPct = totalCost > 0 ? (netBenefit / totalCost) * 100 : 0;
    const payback = totalCost > 0 ? grossRecovered / totalCost : 0;
    const netUnit = params.avg_customer_value * (1 - params.discount_pct / 100);
    const breakevenRet = responded > 0 && netUnit > 0 ? Math.min(100, (campaignCost / netUnit / responded) * 100) : 100;

    return {
      responded: Math.round(responded),
      retained: Math.round(retained),
      grossRecovered,
      discountCost,
      campaignCost,
      totalCost,
      netBenefit,
      roiPct,
      payback,
      breakevenRet,
    };
  }, [params]);

  const chartData = [
    { name: 'Recovered Revenue', value: Math.round(out.grossRecovered), color: '#10b981' },
    { name: 'Discount Cost', value: Math.round(out.discountCost), color: '#f59e0b' },
    { name: 'Campaign Cost', value: Math.round(out.campaignCost), color: '#64748b' },
    { name: 'Net Benefit', value: Math.round(out.netBenefit), color: out.netBenefit >= 0 ? '#4f46e5' : '#ef4444' },
  ];

  const SliderField = ({
    label,
    value,
    min,
    max,
    step,
    display,
    onChange,
  }: {
    label: string;
    value: number;
    min: number;
    max: number;
    step: number;
    display: string;
    onChange: (val: number) => void;
  }) => (
    <div>
      <div className="mb-1.5 flex items-center justify-between text-xs">
        <span className="font-medium text-slate-700">{label}</span>
        <span className="rounded bg-indigo-50 px-2 py-0.5 font-bold text-indigo-700 tabular-nums">{display}</span>
      </div>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(Number(e.target.value))}
        className="sim-slider"
      />
    </div>
  );

  return (
    <Card className="p-5">
      <SectionHeader
        title="Financial Impact & Campaign ROI Simulator"
        subtitle="Model retention economics live before launching discounts or concierge outreach"
        action={
          <div className="flex items-center gap-1.5">
            {Object.entries(PRESETS).map(([key, preset]) => (
              <button
                key={key}
                onClick={() => setParams(preset.values)}
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:border-indigo-300 hover:bg-indigo-50 hover:text-indigo-700"
              >
                {preset.label}
              </button>
            ))}
          </div>
        }
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-5">
          <SliderField
            label="Targeted At-Risk Customers"
            value={params.num_targeted}
            min={50}
            max={4000}
            step={25}
            display={params.num_targeted.toLocaleString()}
            onChange={(v) => setParams({ ...params, num_targeted: v })}
          />
          <SliderField
            label="Campaign Response Rate"
            value={params.response_rate}
            min={2}
            max={80}
            step={1}
            display={`${params.response_rate}%`}
            onChange={(v) => setParams({ ...params, response_rate: v })}
          />
          <SliderField
            label="Retention Conversion (of Responders)"
            value={params.retention_rate}
            min={5}
            max={90}
            step={1}
            display={`${params.retention_rate}%`}
            onChange={(v) => setParams({ ...params, retention_rate: v })}
          />
          <SliderField
            label="Avg Customer Value (CLV)"
            value={params.avg_customer_value}
            min={100}
            max={2500}
            step={20}
            display={formatCurrency(params.avg_customer_value)}
            onChange={(v) => setParams({ ...params, avg_customer_value: v })}
          />
          <SliderField
            label="Incentive / Discount Offered"
            value={params.discount_pct}
            min={0}
            max={45}
            step={1}
            display={`${params.discount_pct}%`}
            onChange={(v) => setParams({ ...params, discount_pct: v })}
          />
          <SliderField
            label="Campaign Cost per Customer"
            value={params.campaign_cost_per_customer}
            min={1}
            max={50}
            step={0.5}
            display={`$${params.campaign_cost_per_customer.toFixed(1)}`}
            onChange={(v) => setParams({ ...params, campaign_cost_per_customer: v })}
          />
        </div>

        <div className="flex flex-col justify-between gap-4 lg:col-span-7">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-3">
              <span className="text-[11px] font-medium text-slate-500">Retained</span>
              <p className="mt-1 text-xl font-bold text-slate-900 tabular-nums">{out.retained.toLocaleString()}</p>
              <span className="text-[10px] text-slate-400">of {out.responded} responders</span>
            </div>
            <div className="rounded-xl border border-emerald-100 bg-emerald-50/60 p-3">
              <span className="text-[11px] font-medium text-emerald-700">Recovered Rev.</span>
              <p className="mt-1 text-xl font-bold text-emerald-800 tabular-nums">
                {formatCurrency(out.grossRecovered, true)}
              </p>
              <span className="text-[10px] text-emerald-600">gross CLV saved</span>
            </div>
            <div className={`rounded-xl border p-3 ${out.netBenefit >= 0 ? 'border-indigo-100 bg-indigo-50/60' : 'border-rose-200 bg-rose-50'}`}>
              <span className={`text-[11px] font-medium ${out.netBenefit >= 0 ? 'text-indigo-700' : 'text-rose-700'}`}>
                Net Benefit
              </span>
              <p className={`mt-1 text-xl font-bold tabular-nums ${out.netBenefit >= 0 ? 'text-indigo-900' : 'text-rose-700'}`}>
                {formatCurrency(out.netBenefit, true)}
              </p>
              <span className="text-[10px] text-slate-500">after cost + discount</span>
            </div>
            <div className="rounded-xl border border-slate-900 bg-slate-900 p-3 text-white">
              <span className="flex items-center gap-1 text-[11px] font-medium text-slate-300">
                <TrendingUp className="h-3 w-3 text-emerald-400" /> Projected ROI
              </span>
              <p className={`mt-1 text-xl font-bold tabular-nums ${out.roiPct >= 0 ? 'text-emerald-400' : 'text-rose-400'}`}>
                {out.roiPct >= 0 ? '+' : ''}
                {out.roiPct.toFixed(0)}%
              </p>
              <span className="text-[10px] text-slate-400">{out.payback.toFixed(1)}x payback</span>
            </div>
          </div>

          <div className="h-56 w-full rounded-xl border border-slate-100 bg-slate-50/40 p-3">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="name" tick={{ fontSize: 11, fill: '#475569' }} axisLine={false} tickLine={false} />
                <YAxis
                  tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`}
                  tick={{ fontSize: 11, fill: '#64748b' }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{ borderRadius: 10, border: '1px solid #e2e8f0', fontSize: 12 }}
                  formatter={(v: number) => [formatCurrency(v), 'Amount']}
                />
                <Bar dataKey="value" radius={[6, 6, 0, 0]} barSize={44}>
                  {chartData.map((entry) => (
                    <Cell key={entry.name} fill={entry.color} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-slate-50 px-4 py-2.5 text-xs text-slate-600">
            <span className="inline-flex items-center gap-1.5">
              <Calculator className="h-3.5 w-3.5 text-indigo-600" />
              Total Campaign Investment: <strong className="text-slate-900 tabular-nums">{formatCurrency(out.totalCost)}</strong>
            </span>
            <span>
              Break-even Retention Rate:{' '}
              <strong className="text-indigo-700 tabular-nums">{out.breakevenRet.toFixed(1)}%</strong>
            </span>
          </div>
        </div>
      </div>
    </Card>
  );
}

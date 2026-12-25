import React from 'react';
import { useRecommendations } from '../hooks/useData';
import { FinancialSimulator } from '../components/simulator/FinancialSimulator';
import { Badge, Card, LoadingState, formatCurrency, riskBadgeClass } from '../components/ui/primitives';

export function RecommendationsPage({
  defaultCustomers,
  defaultClv,
  refreshKey,
}: {
  defaultCustomers?: number;
  defaultClv?: number;
  refreshKey: number;
}) {
  const { playbooks, loading } = useRecommendations(refreshKey);

  return (
    <div className="space-y-5">
      <FinancialSimulator defaultCustomers={defaultCustomers} defaultClv={defaultClv} />

      <div>
        <h3 className="mb-1 text-base font-bold text-slate-900">Retention Playbooks by Risk Tier</h3>
        <p className="mb-4 text-xs text-slate-500">
          Live customer counts and exposed CLV paired with prioritized Problem → Action → Expected Benefit strategies
        </p>

        {loading ? (
          <LoadingState label="Loading retention playbooks..." />
        ) : (
          <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
            {playbooks.map((pb) => (
              <Card key={pb.risk_category} className="overflow-hidden">
                <div
                  className="border-b border-slate-100 px-5 py-4"
                  style={{ borderTop: `4px solid ${pb.color}` }}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge className={riskBadgeClass(pb.risk_category)}>{pb.risk_category} Risk</Badge>
                        <span className="text-[11px] font-medium text-slate-400">Prob {pb.threshold}</span>
                      </div>
                      <h4 className="mt-1.5 text-sm font-bold text-slate-900">{pb.headline}</h4>
                    </div>
                    <div className="text-right">
                      <p className="text-lg font-bold text-slate-900 tabular-nums">
                        {pb.customer_count.toLocaleString()} <span className="text-xs font-normal text-slate-400">accts</span>
                      </p>
                      <p className="text-[11px] font-medium text-rose-600 tabular-nums">
                        {formatCurrency(pb.revenue_at_risk, true)} at risk
                      </p>
                    </div>
                  </div>
                </div>

                <div className="space-y-3 p-5">
                  {pb.recommendations.map((rec) => (
                    <div key={rec.id} className="rounded-xl border border-slate-100 bg-slate-50/70 p-3.5 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-slate-800">{rec.channel}</span>
                        <span className="text-[11px] font-medium text-emerald-700 tabular-nums">
                          +{rec.expected_lift_pct}% est. lift · ${rec.estimated_cost_per_customer}/cust
                        </span>
                      </div>
                      <p className="mt-1.5 font-semibold text-slate-900">{rec.action}</p>
                      <p className="mt-1 text-[11px] text-slate-500">
                        <strong className="text-slate-700">Problem:</strong> {rec.problem}
                      </p>
                      <p className="mt-0.5 text-[11px] text-slate-500">
                        <strong className="text-slate-700">Why:</strong> {rec.reason}
                      </p>
                      <p className="mt-0.5 text-[11px] font-medium text-emerald-700">
                        Benefit: {rec.benefit}
                      </p>
                    </div>
                  ))}
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}

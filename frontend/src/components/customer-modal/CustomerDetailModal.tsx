import React, { useEffect, useState } from 'react';
import { AlertTriangle, ShieldCheck, Sparkles, X } from 'lucide-react';
import { api } from '../../services/api';
import type { CustomerDetail } from '../../types';
import { Badge, formatCurrency, riskBadgeClass } from '../ui/primitives';

export function CustomerDetailModal({
  customerId,
  onClose,
}: {
  customerId: string | null;
  onClose: () => void;
}) {
  const [detail, setDetail] = useState<CustomerDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!customerId) {
      setDetail(null);
      return;
    }
    let active = true;
    setLoading(true);
    setError(null);
    api
      .getCustomerDetail(customerId)
      .then((res) => active && setDetail(res))
      .catch((err) => active && setError(err instanceof Error ? err.message : 'Failed to load customer'))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [customerId]);

  if (!customerId) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-xs"
      onClick={onClose}
    >
      <div
        className="max-h-[90vh] w-full max-w-4xl overflow-y-auto rounded-2xl border border-slate-200 bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="sticky top-0 z-10 flex items-center justify-between border-b border-slate-100 bg-white/95 px-6 py-4 backdrop-blur-md">
          <div>
            <div className="flex items-center gap-2.5">
              <h3 className="text-lg font-bold text-slate-900">{customerId}</h3>
              {detail && (
                <>
                  <Badge className={riskBadgeClass(detail.customer.risk_category)}>
                    {detail.customer.risk_category} Risk
                  </Badge>
                  <Badge className="bg-slate-100 text-slate-700">{detail.customer.segment}</Badge>
                </>
              )}
            </div>
            {detail && (
              <p className="mt-0.5 text-xs text-slate-500">
                {detail.customer.location} · {detail.customer.acquisition_channel} · Preferred:{' '}
                {detail.customer.preferred_category}
              </p>
            )}
          </div>
          <button
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="space-y-6 p-6">
          {loading && <p className="py-12 text-center text-sm text-slate-400">Loading customer intelligence...</p>}
          {error && <p className="rounded-xl bg-rose-50 p-4 text-sm text-rose-700">{error}</p>}

          {detail && (
            <>
              {/* Key Stats Row */}
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
                {[
                  { label: 'Churn Prob.', val: `${(detail.customer.churn_probability * 100).toFixed(1)}%`, highlight: 'text-rose-600' },
                  { label: 'Revenue at Risk', val: formatCurrency(detail.customer.revenue_at_risk), highlight: 'text-orange-600' },
                  { label: 'Est. 12m CLV', val: formatCurrency(detail.customer.clv_estimate) },
                  { label: 'Lifetime Spend', val: formatCurrency(detail.customer.monetary) },
                  { label: 'RFM Score', val: `${detail.customer.rfm_code} (R${detail.customer.r_score} F${detail.customer.f_score} M${detail.customer.m_score})` },
                ].map((stat) => (
                  <div key={stat.label} className="rounded-xl border border-slate-100 bg-slate-50/80 p-3">
                    <p className="text-[11px] font-medium text-slate-500">{stat.label}</p>
                    <p className={`mt-1 text-base font-bold tabular-nums ${stat.highlight || 'text-slate-900'}`}>
                      {stat.val}
                    </p>
                  </div>
                ))}
              </div>

              {/* SHAP / Feature Attribution Panel */}
              {detail.explanation && (
                <div className="rounded-2xl border border-slate-200/80 bg-slate-50/50 p-4">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <Sparkles className="h-4 w-4 text-indigo-600" />
                      <h4 className="text-sm font-semibold text-slate-900">
                        Individual Churn Explanation (Explainable AI)
                      </h4>
                    </div>
                    <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-medium text-indigo-700">
                      Method: {detail.explanation.method}
                    </span>
                  </div>

                  <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                    <div className="rounded-xl border border-rose-100 bg-white p-3">
                      <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-rose-700">
                        <AlertTriangle className="h-3.5 w-3.5" /> Top Factors Increasing Churn Risk
                      </p>
                      {detail.explanation.top_risk_drivers.length === 0 ? (
                        <p className="text-xs text-slate-400">No strong upward risk drivers detected.</p>
                      ) : (
                        <div className="space-y-2">
                          {detail.explanation.top_risk_drivers.map((d) => (
                            <div key={d.feature}>
                              <div className="flex justify-between text-xs">
                                <span className="font-medium text-slate-800">{d.label}</span>
                                <span className="font-semibold text-rose-600 tabular-nums">+{d.impact.toFixed(3)}</span>
                              </div>
                              <div className="mt-0.5 flex items-center justify-between text-[10px] text-slate-400 tabular-nums">
                                <span>Value: {d.value} (median: {d.baseline})</span>
                              </div>
                              <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-rose-50">
                                <div
                                  className="h-full rounded-full bg-rose-500"
                                  style={{ width: `${Math.min(100, Math.max(12, Math.abs(d.impact) * 320))}%` }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>

                    <div className="rounded-xl border border-emerald-100 bg-white p-3">
                      <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-emerald-700">
                        <ShieldCheck className="h-3.5 w-3.5" /> Top Protective / Retention Factors
                      </p>
                      {detail.explanation.top_protective_factors.length === 0 ? (
                        <p className="text-xs text-slate-400">No strong protective factors detected.</p>
                      ) : (
                        <div className="space-y-2">
                          {detail.explanation.top_protective_factors.map((d) => (
                            <div key={d.feature}>
                              <div className="flex justify-between text-xs">
                                <span className="font-medium text-slate-800">{d.label}</span>
                                <span className="font-semibold text-emerald-600 tabular-nums">{d.impact.toFixed(3)}</span>
                              </div>
                              <div className="mt-0.5 flex items-center justify-between text-[10px] text-slate-400 tabular-nums">
                                <span>Value: {d.value} (median: {d.baseline})</span>
                              </div>
                              <div className="mt-1 h-1.5 w-full overflow-hidden rounded-full bg-emerald-50">
                                <div
                                  className="h-full rounded-full bg-emerald-500"
                                  style={{ width: `${Math.min(100, Math.max(12, Math.abs(d.impact) * 320))}%` }}
                                />
                              </div>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}

              {/* Tailored Retention Recommendations */}
              <div>
                <h4 className="mb-2.5 text-sm font-semibold text-slate-900">Recommended Retention Actions</h4>
                <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                  {detail.recommendations.map((rec) => (
                    <div key={rec.id} className="rounded-xl border border-slate-200 bg-white p-3.5">
                      <div className="flex items-center justify-between gap-2">
                        <Badge className={riskBadgeClass(rec.priority)}>{rec.priority} Priority</Badge>
                        <span className="text-[11px] font-medium text-slate-400">{rec.channel}</span>
                      </div>
                      <p className="mt-2 text-xs font-semibold text-slate-900">{rec.action}</p>
                      <p className="mt-1 text-[11px] text-slate-500"><strong className="text-slate-700">Problem:</strong> {rec.problem}</p>
                      <p className="mt-1 text-[11px] text-emerald-700"><strong>Expected Impact:</strong> {rec.benefit}</p>
                    </div>
                  ))}
                </div>
              </div>

              {/* Recent Orders */}
              <div>
                <h4 className="mb-2.5 text-sm font-semibold text-slate-900">
                  Recent Order History ({detail.orders.length})
                </h4>
                <div className="overflow-x-auto rounded-xl border border-slate-200">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 text-[11px] text-slate-500">
                      <tr>
                        <th className="px-3 py-2">Order ID</th>
                        <th className="px-3 py-2">Date</th>
                        <th className="px-3 py-2">Category</th>
                        <th className="px-3 py-2">Payment</th>
                        <th className="px-3 py-2 text-right">Discount</th>
                        <th className="px-3 py-2 text-right">Amount</th>
                        <th className="px-3 py-2">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {detail.orders.slice(0, 10).map((o) => (
                        <tr key={o.order_id}>
                          <td className="px-3 py-2 font-mono text-[11px] text-slate-700">{o.order_id}</td>
                          <td className="px-3 py-2 tabular-nums text-slate-600">{o.order_date}</td>
                          <td className="px-3 py-2 text-slate-700">{o.product_category}</td>
                          <td className="px-3 py-2 text-slate-500">{o.payment_method}</td>
                          <td className="px-3 py-2 text-right tabular-nums text-slate-500">{o.discount_pct}%</td>
                          <td className="px-3 py-2 text-right font-semibold tabular-nums text-slate-900">
                            {formatCurrency(o.amount)}
                          </td>
                          <td className="px-3 py-2">
                            {o.returned ? (
                              <span className="text-[11px] font-medium text-rose-600">Returned</span>
                            ) : (
                              <span className="text-[11px] font-medium text-emerald-600">Completed</span>
                            )}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

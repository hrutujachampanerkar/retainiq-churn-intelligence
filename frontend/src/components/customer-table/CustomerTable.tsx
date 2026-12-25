import React, { useEffect, useState } from 'react';
import { ArrowUpDown, ChevronLeft, ChevronRight, Download, Search } from 'lucide-react';
import { api } from '../../services/api';
import { useExport } from '../../hooks/useExport';
import type { CustomerSummary, GlobalFilters } from '../../types';
import { Badge, Card, formatCurrency, riskBadgeClass } from '../ui/primitives';

export function CustomerTable({
  filters,
  onSelectCustomer,
  refreshKey = 0,
}: {
  filters: GlobalFilters;
  onSelectCustomer: (customerId: string) => void;
  refreshKey?: number;
}) {
  const [search, setSearch] = useState('');
  const [debouncedSearch, setDebouncedSearch] = useState('');
  const [sortBy, setSortBy] = useState('revenue_at_risk');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [page, setPage] = useState(1);
  const pageSize = 15;

  const [rows, setRows] = useState<CustomerSummary[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(1);
  const [loading, setLoading] = useState(true);
  const { exporting, exportCustomersCsv } = useExport();

  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 280);
    return () => clearTimeout(t);
  }, [search]);

  useEffect(() => {
    setPage(1);
  }, [filters.segment, filters.risk_category, filters.channel]);

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .getCustomers({
        search: debouncedSearch,
        segment: filters.segment,
        risk_category: filters.risk_category,
        channel: filters.channel,
        sort_by: sortBy,
        sort_dir: sortDir,
        page,
        page_size: pageSize,
      })
      .then((res) => {
        if (!active) return;
        setRows(res.items);
        setTotal(res.total);
        setTotalPages(res.total_pages);
      })
      .catch(() => active && setRows([]))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [debouncedSearch, filters.segment, filters.risk_category, filters.channel, sortBy, sortDir, page, refreshKey]);

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'));
    } else {
      setSortBy(col);
      setSortDir('desc');
    }
  };

  const Th = ({ col, label, align = 'left' }: { col: string; label: string; align?: 'left' | 'right' }) => (
    <th
      className={`cursor-pointer select-none whitespace-nowrap px-4 py-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500 hover:text-slate-800 ${
        align === 'right' ? 'text-right' : 'text-left'
      }`}
      onClick={() => toggleSort(col)}
    >
      <span className={`inline-flex items-center gap-1 ${align === 'right' ? 'flex-row-reverse' : ''}`}>
        {label}
        <ArrowUpDown className={`h-3 w-3 ${sortBy === col ? 'text-indigo-600' : 'text-slate-300'}`} />
      </span>
    </th>
  );

  return (
    <Card className="overflow-hidden">
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
        <div className="relative w-full max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search customer ID, location, segment..."
            className="w-full rounded-xl border border-slate-200 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-800 outline-none focus:border-indigo-500 focus:bg-white focus:ring-2 focus:ring-indigo-500/20"
          />
        </div>

        <div className="flex items-center gap-3">
          <span className="text-xs text-slate-500 tabular-nums">
            <strong className="text-slate-800">{total.toLocaleString()}</strong> customers
          </span>
          <button
            onClick={() =>
              exportCustomersCsv({
                search: debouncedSearch,
                segment: filters.segment,
                risk_category: filters.risk_category,
                channel: filters.channel,
              })
            }
            disabled={exporting === 'csv'}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            <Download className="h-3.5 w-3.5" />
            {exporting === 'csv' ? 'Exporting...' : 'Export CSV'}
          </button>
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-slate-100 bg-slate-50/70">
            <tr>
              <Th col="customer_id" label="Customer ID" />
              <Th col="segment" label="Segment" />
              <Th col="recency" label="Recency" align="right" />
              <Th col="frequency" label="Freq." align="right" />
              <Th col="monetary" label="Monetary" align="right" />
              <Th col="rfm_total" label="RFM" align="right" />
              <Th col="churn_probability" label="Churn Prob." align="right" />
              <Th col="revenue_at_risk" label="Rev. at Risk" align="right" />
              <Th col="risk_category" label="Risk Tier" />
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {loading ? (
              <tr>
                <td colSpan={9} className="py-12 text-center text-slate-400">
                  Loading customer records...
                </td>
              </tr>
            ) : rows.length === 0 ? (
              <tr>
                <td colSpan={9} className="py-12 text-center text-slate-400">
                  No customers match the current search or filters.
                </td>
              </tr>
            ) : (
              rows.map((row) => (
                <tr
                  key={row.customer_id}
                  onClick={() => onSelectCustomer(row.customer_id)}
                  className="cursor-pointer transition-colors hover:bg-indigo-50/40"
                >
                  <td className="whitespace-nowrap px-4 py-3 font-semibold text-indigo-700">
                    <div>{row.customer_id}</div>
                    <div className="text-[10px] font-normal text-slate-400">{row.location || '—'}</div>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-slate-700">{row.segment}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-slate-600">{row.recency}d</td>
                  <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums text-slate-600">{row.frequency}</td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-medium tabular-nums text-slate-900">
                    {formatCurrency(row.monetary)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums">
                    <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">
                      {row.rfm_code}
                    </span>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right tabular-nums">
                    <div className="flex items-center justify-end gap-2">
                      <div className="h-1.5 w-14 overflow-hidden rounded-full bg-slate-100">
                        <div
                          className={`h-full rounded-full ${
                            row.churn_probability > 0.8
                              ? 'bg-rose-500'
                              : row.churn_probability >= 0.6
                              ? 'bg-orange-500'
                              : row.churn_probability >= 0.3
                              ? 'bg-amber-400'
                              : 'bg-emerald-500'
                          }`}
                          style={{ width: `${Math.round(row.churn_probability * 100)}%` }}
                        />
                      </div>
                      <span className="w-11 text-right font-semibold text-slate-800">
                        {(row.churn_probability * 100).toFixed(1)}%
                      </span>
                    </div>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 text-right font-semibold tabular-nums text-slate-900">
                    {formatCurrency(row.revenue_at_risk)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3">
                    <Badge className={riskBadgeClass(row.risk_category)}>{row.risk_category}</Badge>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="flex items-center justify-between border-t border-slate-100 bg-slate-50/50 px-5 py-3 text-xs text-slate-500">
        <span className="tabular-nums">
          Page <strong className="text-slate-800">{page}</strong> of <strong className="text-slate-800">{totalPages}</strong>
        </span>
        <div className="flex items-center gap-1.5">
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" /> Prev
          </button>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1 font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            Next <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </Card>
  );
}

import React from 'react';
import { FileDown, Filter, RefreshCw, RotateCcw } from 'lucide-react';
import type { GlobalFilters } from '../../types';

export function Topbar({
  title,
  subtitle,
  filters,
  availableSegments,
  availableChannels,
  onChangeFilters,
  onExportPdf,
  exportingPdf,
  onRefresh,
}: {
  title: string;
  subtitle: string;
  filters: GlobalFilters;
  availableSegments: string[];
  availableChannels: string[];
  onChangeFilters: (next: GlobalFilters) => void;
  onExportPdf: () => void;
  exportingPdf: boolean;
  onRefresh: () => void;
}) {
  const hasFilters =
    filters.segment !== 'All' || filters.risk_category !== 'All' || filters.channel !== 'All';

  return (
    <header className="sticky top-0 z-20 border-b border-slate-200/80 bg-white/90 px-6 py-3.5 backdrop-blur-md">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-bold tracking-tight text-slate-900">{title}</h2>
          <p className="text-xs text-slate-500">{subtitle}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="hidden items-center gap-1.5 text-xs font-medium text-slate-500 sm:flex">
            <Filter className="h-3.5 w-3.5" />
          </div>

          <select
            aria-label="Filter by segment"
            value={filters.segment}
            onChange={(e) => onChangeFilters({ ...filters, segment: e.target.value })}
            className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
          >
            <option value="All">All Segments</option>
            {availableSegments.map((s) => (
              <option key={s} value={s}>{s}</option>
            ))}
          </select>

          <select
            aria-label="Filter by risk"
            value={filters.risk_category}
            onChange={(e) => onChangeFilters({ ...filters, risk_category: e.target.value })}
            className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
          >
            <option value="All">All Risk Tiers</option>
            <option value="Critical">Critical (&gt;80%)</option>
            <option value="High">High (60–80%)</option>
            <option value="Medium">Medium (30–60%)</option>
            <option value="Low">Low (&lt;30%)</option>
          </select>

          <select
            aria-label="Filter by channel"
            value={filters.channel}
            onChange={(e) => onChangeFilters({ ...filters, channel: e.target.value })}
            className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
          >
            <option value="All">All Channels</option>
            {availableChannels.map((c) => (
              <option key={c} value={c}>{c}</option>
            ))}
          </select>

          <select
            aria-label="Select time window"
            value={filters.months}
            onChange={(e) => onChangeFilters({ ...filters, months: Number(e.target.value) })}
            className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1.5 text-xs font-medium text-slate-700 outline-none focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20"
          >
            <option value={6}>Last 6 months</option>
            <option value={12}>Last 12 months</option>
            <option value={24}>Last 24 months</option>
            <option value={30}>Full history (30m)</option>
          </select>

          {hasFilters && (
            <button
              onClick={() => onChangeFilters({ segment: 'All', risk_category: 'All', channel: 'All', months: filters.months })}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-100"
              title="Reset filters"
            >
              <RotateCcw className="h-3.5 w-3.5" />
            </button>
          )}

          <button
            onClick={onRefresh}
            className="inline-flex items-center gap-1 rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
            title="Refresh data"
          >
            <RefreshCw className="h-3.5 w-3.5" />
          </button>

          <button
            onClick={onExportPdf}
            disabled={exportingPdf}
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-3 py-1.5 text-xs font-semibold text-white shadow-sm transition hover:bg-slate-800 disabled:opacity-60"
          >
            <FileDown className="h-3.5 w-3.5" />
            {exportingPdf ? 'Generating...' : 'Export PDF Report'}
          </button>
        </div>
      </div>
    </header>
  );
}

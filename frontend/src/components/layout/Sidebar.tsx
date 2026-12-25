import React from 'react';
import {
  BrainCircuit,
  Database,
  Grid3x3,
  LayoutDashboard,
  Lightbulb,
  Users,
  Activity,
} from 'lucide-react';

export type NavTab =
  | 'overview'
  | 'customers'
  | 'rfm'
  | 'churn'
  | 'recommendations'
  | 'pipeline';

const NAV_ITEMS: Array<{ id: NavTab; label: string; desc: string; icon: React.ComponentType<{ className?: string }> }> = [
  { id: 'overview', label: 'Overview', desc: 'KPIs & Revenue Trends', icon: LayoutDashboard },
  { id: 'customers', label: 'Customers', desc: 'Explorer & SHAP Details', icon: Users },
  { id: 'rfm', label: 'RFM Matrix', desc: 'Segments & 5×5 Heatmap', icon: Grid3x3 },
  { id: 'churn', label: 'Churn & ML', desc: 'Models, ROC & SHAP', icon: BrainCircuit },
  { id: 'recommendations', label: 'Retention & ROI', desc: 'Playbooks & Simulator', icon: Lightbulb },
  { id: 'pipeline', label: 'Data & Pipeline', desc: 'Upload, Quality & Health', icon: Database },
];

export function Sidebar({
  activeTab,
  onChangeTab,
  modelName,
  modelAuc,
}: {
  activeTab: NavTab;
  onChangeTab: (tab: NavTab) => void;
  modelName?: string | null;
  modelAuc?: number | null;
}) {
  return (
    <aside className="flex w-64 shrink-0 flex-col bg-slate-950 text-slate-200">
      <div className="flex items-center gap-3 border-b border-slate-800/80 px-5 py-5">
        <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-500 to-emerald-500 text-white shadow-lg shadow-indigo-500/20">
          <Activity className="h-5 w-5" />
        </div>
        <div>
          <h1 className="text-base font-bold tracking-tight text-white">RetainIQ</h1>
          <p className="text-[11px] font-medium text-slate-400">Retention Intelligence</p>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-4">
        <p className="px-3 pb-2 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
          Analytics Workspace
        </p>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onChangeTab(item.id)}
              className={`group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-all ${
                active
                  ? 'bg-indigo-600 text-white shadow-sm shadow-indigo-500/30'
                  : 'text-slate-300 hover:bg-slate-900 hover:text-white'
              }`}
            >
              <Icon className={`h-4 w-4 shrink-0 ${active ? 'text-white' : 'text-slate-400 group-hover:text-indigo-300'}`} />
              <div className="min-w-0">
                <p className="truncate text-sm font-medium leading-tight">{item.label}</p>
                <p className={`truncate text-[10px] ${active ? 'text-indigo-100' : 'text-slate-500'}`}>
                  {item.desc}
                </p>
              </div>
            </button>
          );
        })}
      </nav>

      <div className="border-t border-slate-800/80 p-4">
        <div className="rounded-xl bg-slate-900/90 p-3 ring-1 ring-slate-800">
          <div className="flex items-center justify-between">
            <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">Active Model</span>
            <span className="inline-flex items-center gap-1 text-[10px] font-medium text-emerald-400">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
              Live
            </span>
          </div>
          <p className="mt-1 truncate text-xs font-semibold text-white">{modelName || 'Not trained yet'}</p>
          {modelAuc !== undefined && modelAuc !== null && (
            <p className="mt-0.5 text-[11px] text-slate-400 tabular-nums">
              Test ROC-AUC: <span className="font-semibold text-emerald-300">{modelAuc.toFixed(4)}</span>
            </p>
          )}
        </div>
      </div>
    </aside>
  );
}

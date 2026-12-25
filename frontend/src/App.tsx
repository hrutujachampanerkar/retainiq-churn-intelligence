import React, { useState } from 'react';
import { Sidebar, type NavTab } from './components/layout/Sidebar';
import { Topbar } from './components/layout/Topbar';
import { CustomerDetailModal } from './components/customer-modal/CustomerDetailModal';
import { useChurn, useDashboardOverview } from './hooks/useData';
import { useExport } from './hooks/useExport';
import type { GlobalFilters } from './types';
import { OverviewPage } from './pages/OverviewPage';
import { CustomersPage } from './pages/CustomersPage';
import { RFMPage } from './pages/RFMPage';
import { ChurnModelPage } from './pages/ChurnModelPage';
import { RecommendationsPage } from './pages/RecommendationsPage';
import { DataPipelinePage } from './pages/DataPipelinePage';

const PAGE_META: Record<NavTab, { title: string; subtitle: string }> = {
  overview: {
    title: 'Executive Overview',
    subtitle: 'Live customer health, revenue velocity, and churn risk exposure from SQL',
  },
  customers: {
    title: 'Customer Explorer',
    subtitle: 'Searchable, sortable customer intelligence table with SHAP explanations',
  },
  rfm: {
    title: 'RFM Segmentation Matrix',
    subtitle: 'Percentile Recency, Frequency & Monetary cohorts and 5×5 heatmap',
  },
  churn: {
    title: 'Churn Modeling & Explainable AI',
    subtitle: 'Model benchmarks, ROC curves, feature importance, and live scoring',
  },
  recommendations: {
    title: 'Retention Playbooks & ROI Simulator',
    subtitle: 'Actionable strategies per risk tier with interactive campaign economics',
  },
  pipeline: {
    title: 'Data Ingestion & Pipeline Health',
    subtitle: 'Upload CSV/Excel/Parquet files, audit data quality, and orchestrate runs',
  },
};

export function App() {
  const [activeTab, setActiveTab] = useState<NavTab>('overview');
  const [filters, setFilters] = useState<GlobalFilters>({
    segment: 'All',
    risk_category: 'All',
    channel: 'All',
    months: 12,
  });
  const [refreshKey, setRefreshKey] = useState(0);
  const [selectedCustomerId, setSelectedCustomerId] = useState<string | null>(null);

  const overview = useDashboardOverview(filters, refreshKey);
  const churn = useChurn(refreshKey);
  const { exporting, exportExecutivePdf } = useExport();

  const bumpRefresh = () => setRefreshKey((k) => k + 1);
  const meta = PAGE_META[activeTab];

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900">
      <Sidebar
        activeTab={activeTab}
        onChangeTab={setActiveTab}
        modelName={churn.metrics?.model_name}
        modelAuc={churn.metrics?.best_metrics?.roc_auc}
      />

      <div className="flex min-w-0 flex-1 flex-col">
        <Topbar
          title={meta.title}
          subtitle={meta.subtitle}
          filters={filters}
          availableSegments={overview.data?.available_segments || []}
          availableChannels={overview.data?.available_channels || []}
          onChangeFilters={setFilters}
          onExportPdf={() =>
            exportExecutivePdf({
              segment: filters.segment,
              risk_category: filters.risk_category,
            })
          }
          exportingPdf={exporting === 'pdf'}
          onRefresh={bumpRefresh}
        />

        <main className="mx-auto w-full max-w-[1440px] flex-1 p-6">
          {activeTab === 'overview' && (
            <OverviewPage
              data={overview.data}
              loading={overview.loading}
              error={overview.error}
              onRetry={overview.reload}
              onSelectCustomer={setSelectedCustomerId}
              onNavigate={(tab) => setActiveTab(tab)}
            />
          )}

          {activeTab === 'customers' && (
            <CustomersPage
              filters={filters}
              onSelectCustomer={setSelectedCustomerId}
              refreshKey={refreshKey}
            />
          )}

          {activeTab === 'rfm' && (
            <RFMPage
              filters={filters}
              onFilterSegment={(seg) => {
                setFilters({ ...filters, segment: seg });
                setActiveTab('customers');
              }}
              refreshKey={refreshKey}
            />
          )}

          {activeTab === 'churn' && (
            <ChurnModelPage
              onSelectCustomer={setSelectedCustomerId}
              onModelRetrained={bumpRefresh}
              refreshKey={refreshKey}
            />
          )}

          {activeTab === 'recommendations' && (
            <RecommendationsPage
              defaultCustomers={overview.data?.high_risk_customers || 800}
              defaultClv={overview.data?.avg_clv || 680}
              refreshKey={refreshKey}
            />
          )}

          {activeTab === 'pipeline' && (
            <DataPipelinePage onDataChanged={bumpRefresh} refreshKey={refreshKey} />
          )}
        </main>
      </div>

      <CustomerDetailModal
        customerId={selectedCustomerId}
        onClose={() => setSelectedCustomerId(null)}
      />
    </div>
  );
}

export default App;

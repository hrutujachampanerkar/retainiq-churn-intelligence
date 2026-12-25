import React from 'react';
import type { GlobalFilters } from '../types';
import { CustomerTable } from '../components/customer-table/CustomerTable';

export function CustomersPage({
  filters,
  onSelectCustomer,
  refreshKey,
}: {
  filters: GlobalFilters;
  onSelectCustomer: (id: string) => void;
  refreshKey: number;
}) {
  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-indigo-100 bg-gradient-to-r from-indigo-50/80 via-white to-emerald-50/50 px-5 py-3.5 text-xs text-slate-700">
        Click any customer row to inspect their <strong>RFM profile</strong>, individual{' '}
        <strong>SHAP churn explanation</strong>, recent order history, and tailored{' '}
        <strong>retention recommendations</strong>.
      </div>
      <CustomerTable filters={filters} onSelectCustomer={onSelectCustomer} refreshKey={refreshKey} />
    </div>
  );
}

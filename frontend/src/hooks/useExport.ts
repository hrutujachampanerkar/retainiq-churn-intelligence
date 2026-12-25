import { useState } from 'react';
import { api } from '../services/api';

export function useExport() {
  const [exporting, setExporting] = useState<'csv' | 'pdf' | null>(null);

  const triggerDownload = async (url: string, fallbackName: string, kind: 'csv' | 'pdf') => {
    setExporting(kind);
    try {
      const res = await fetch(url);
      if (!res.ok) throw new Error(`Export failed (${res.status})`);
      const blob = await res.blob();
      const objectUrl = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = objectUrl;
      const disp = res.headers.get('Content-Disposition');
      const match = disp?.match(/filename="?([^"]+)"?/i);
      a.download = match?.[1] || fallbackName;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(objectUrl);
    } finally {
      setExporting(null);
    }
  };

  const exportCustomersCsv = (params: {
    search?: string;
    segment?: string;
    risk_category?: string;
    channel?: string;
  }) => triggerDownload(api.getCustomersExportUrl(params), 'retainiq_customers.csv', 'csv');

  const exportExecutivePdf = (params: { segment?: string; risk_category?: string }) =>
    triggerDownload(api.getExecutivePdfUrl(params), 'RetainIQ_Executive_Summary.pdf', 'pdf');

  return { exporting, exportCustomersCsv, exportExecutivePdf };
}

import React, { useRef, useState } from 'react';
import { AlertCircle, CheckCircle2, FileSpreadsheet, UploadCloud } from 'lucide-react';
import { api } from '../../services/api';
import { Card, SectionHeader } from '../ui/primitives';

export function FileUploader({ onSuccess }: { onSuccess?: () => void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [replaceExisting, setReplaceExisting] = useState(false);
  const [autoReprocess, setAutoReprocess] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<{
    status: string;
    source_name?: string;
    new_customers?: number;
    new_orders?: number;
    total_rows: number;
    accepted_rows: number;
    duplicate_rows: number;
    invalid_rows: number;
    column_mapping: Record<string, string>;
    warnings: string[];
    errors: string[];
  } | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const handleFile = async (file: File) => {
    setUploading(true);
    setErrorMsg(null);
    setResult(null);
    try {
      const res = await api.uploadFile(file, replaceExisting, autoReprocess);
      setResult(res);
      if (res.status === 'success' && onSuccess) {
        onSuccess();
      }
    } catch (err) {
      setErrorMsg(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  return (
    <Card className="p-5">
      <SectionHeader
        title="Upload Transaction Data (CSV / Excel / Parquet)"
        subtitle="Auto-detects schema mapping, validates dates & positive amounts, strips duplicates, and loads into SQL"
      />

      <div
        onDragOver={(e) => {
          e.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setDragging(false);
          const file = e.dataTransfer.files?.[0];
          if (file) handleFile(file);
        }}
        onClick={() => inputRef.current?.click()}
        className={`flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed px-6 py-10 text-center transition ${
          dragging
            ? 'border-indigo-500 bg-indigo-50/70'
            : 'border-slate-300 bg-slate-50/60 hover:border-indigo-400 hover:bg-indigo-50/30'
        }`}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".csv,.xlsx,.xls,.parquet"
          className="hidden"
          onChange={(e) => {
            const f = e.target.files?.[0];
            if (f) handleFile(f);
            e.target.value = '';
          }}
        />
        <div className="mb-3 flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-100 text-indigo-600">
          {uploading ? (
            <div className="h-6 w-6 animate-spin rounded-full border-2 border-indigo-600 border-t-transparent" />
          ) : (
            <UploadCloud className="h-6 w-6" />
          )}
        </div>
        <p className="text-sm font-semibold text-slate-900">
          {uploading ? 'Validating & ingesting dataset...' : 'Drop CSV, Excel, or Parquet file here'}
        </p>
        <p className="mt-1 text-xs text-slate-500">
          Required columns (auto-mapped): <code className="rounded bg-slate-200/70 px-1">customer_id</code>,{' '}
          <code className="rounded bg-slate-200/70 px-1">order_date</code>,{' '}
          <code className="rounded bg-slate-200/70 px-1">amount</code>
        </p>
      </div>

      <div className="mt-4 flex flex-wrap items-center gap-5 text-xs text-slate-600">
        <label className="flex cursor-pointer items-center gap-2">
          <input
            type="checkbox"
            checked={replaceExisting}
            onChange={(e) => setReplaceExisting(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
          />
          Replace existing database records
        </label>
        <label className="flex cursor-pointer items-center gap-2">
          <input
            type="checkbox"
            checked={autoReprocess}
            onChange={(e) => setAutoReprocess(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
          />
          Automatically recompute RFM &amp; churn scores after upload
        </label>
      </div>

      {errorMsg && (
        <div className="mt-4 flex items-start gap-2 rounded-xl border border-rose-200 bg-rose-50 p-3 text-xs text-rose-700">
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
          <span>{errorMsg}</span>
        </div>
      )}

      {result && (
        <div
          className={`mt-4 rounded-xl border p-4 text-xs ${
            result.status === 'success'
              ? 'border-emerald-200 bg-emerald-50/70 text-emerald-900'
              : 'border-rose-200 bg-rose-50/70 text-rose-900'
          }`}
        >
          <div className="flex items-center gap-2 font-semibold">
            {result.status === 'success' ? (
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
            ) : (
              <AlertCircle className="h-4 w-4 text-rose-600" />
            )}
            <span>
              {result.status === 'success'
                ? `Successfully ingested ${result.source_name}`
                : 'Ingestion rejected by validation'}
            </span>
          </div>

          <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-4">
            <div className="rounded-lg bg-white/80 p-2">
              <span className="text-[10px] text-slate-500">Total Rows</span>
              <p className="text-sm font-bold tabular-nums">{result.total_rows.toLocaleString()}</p>
            </div>
            <div className="rounded-lg bg-white/80 p-2">
              <span className="text-[10px] text-slate-500">Accepted</span>
              <p className="text-sm font-bold text-emerald-700 tabular-nums">{result.accepted_rows.toLocaleString()}</p>
            </div>
            <div className="rounded-lg bg-white/80 p-2">
              <span className="text-[10px] text-slate-500">Duplicates Removed</span>
              <p className="text-sm font-bold text-amber-700 tabular-nums">{result.duplicate_rows.toLocaleString()}</p>
            </div>
            <div className="rounded-lg bg-white/80 p-2">
              <span className="text-[10px] text-slate-500">Invalid Dropped</span>
              <p className="text-sm font-bold text-rose-700 tabular-nums">{result.invalid_rows.toLocaleString()}</p>
            </div>
          </div>

          {Object.keys(result.column_mapping || {}).length > 0 && (
            <div className="mt-3">
              <p className="mb-1 flex items-center gap-1 font-medium text-slate-700">
                <FileSpreadsheet className="h-3.5 w-3.5" /> Auto-Detected Column Mapping
              </p>
              <div className="flex flex-wrap gap-1.5">
                {Object.entries(result.column_mapping).map(([canon, src]) => (
                  <span key={canon} className="rounded bg-white/90 px-2 py-0.5 font-mono text-[10px] text-slate-700">
                    {src} → {canon}
                  </span>
                ))}
              </div>
            </div>
          )}

          {result.warnings?.length > 0 && (
            <ul className="mt-2 list-inside list-disc space-y-0.5 text-[11px] text-amber-800">
              {result.warnings.map((w, i) => (
                <li key={i}>{w}</li>
              ))}
            </ul>
          )}

          {result.errors?.length > 0 && (
            <ul className="mt-2 list-inside list-disc space-y-0.5 text-[11px] text-rose-800">
              {result.errors.map((e, i) => (
                <li key={i}>{e}</li>
              ))}
            </ul>
          )}
        </div>
      )}
    </Card>
  );
}

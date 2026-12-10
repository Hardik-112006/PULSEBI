import { useEffect, useState } from 'react';
import { CheckCircle2, Database, FileSpreadsheet, Sparkles } from 'lucide-react';
import { Link } from 'react-router-dom';
import { fetchDatasets, importDemoDataset } from '../../services/api';
import type { Dataset } from '../../types/api';

const NOVAMART_FILES = [
  { file: 'sales_transactions.csv', label: 'Sales Transactions (24 orders, Q1-Q4)' },
  { file: 'products.csv', label: 'Products Catalog' },
  { file: 'customers.csv', label: 'Customers Directory' },
  { file: 'quarterly_targets.csv', label: 'Quarterly Targets' },
  { file: 'inventory_snapshot.csv', label: 'Inventory Snapshot' },
];

export function AnalystOverviewPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [importing, setImporting] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const load = () => {
    fetchDatasets().then((res) => setDatasets(res.results));
  };

  useEffect(() => {
    load();
  }, []);

  const handleImportDemo = async (filename: string) => {
    setImporting(filename);
    setMessage(null);
    try {
      const ds = await importDemoDataset(filename);
      setMessage(`Imported & cleaned "${ds.name}" (${ds.row_count} rows).`);
      load();
    } finally {
      setImporting(null);
    }
  };

  const completed = datasets.filter((d) => d.processing_status === 'COMPLETED').length;
  const pending = datasets.filter((d) => d.processing_status === 'PENDING').length;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Data Analyst Workspace</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Ingest CSV/Excel files, execute ETL cleaning & validation, and evaluate ML models.
          </p>
        </div>
        <Link
          to="/data-management"
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          Open Data & ETL Console
        </Link>
      </div>

      {message && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-sm text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300">
          {message}
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase text-slate-500">Total Datasets</span>
            <Database className="h-4 w-4 text-indigo-600" />
          </div>
          <p className="mt-2 text-2xl font-bold">{datasets.length}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase text-slate-500">ETL Completed</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-600" />
          </div>
          <p className="mt-2 text-2xl font-bold">{completed}</p>
        </div>
        <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold uppercase text-slate-500">Pending Cleaning</span>
            <Sparkles className="h-4 w-4 text-amber-600" />
          </div>
          <p className="mt-2 text-2xl font-bold">{pending}</p>
        </div>
      </div>

      {/* NovaMart Retail Demo Dataset Import */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center gap-2">
          <FileSpreadsheet className="h-5 w-5 text-indigo-600" />
          <h2 className="text-base font-semibold">NovaMart Retail Demo Datasets</h2>
          <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
            Demo Company
          </span>
        </div>
        <p className="mt-1 text-xs text-slate-500">
          One-click import & automated ETL for NovaMart Retail sample datasets:
        </p>
        <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {NOVAMART_FILES.map((item) => (
            <button
              key={item.file}
              type="button"
              disabled={importing === item.file}
              onClick={() => handleImportDemo(item.file)}
              className="flex flex-col items-start rounded-lg border border-slate-200 p-3.5 text-left transition-colors hover:border-indigo-400 hover:bg-indigo-50/40 dark:border-slate-700 dark:hover:bg-indigo-950/20"
            >
              <span className="text-sm font-semibold">{item.file}</span>
              <span className="mt-0.5 text-xs text-slate-500">{item.label}</span>
              <span className="mt-2 text-xs font-semibold text-indigo-600">
                {importing === item.file ? 'Importing & Running ETL...' : 'Import & Run ETL →'}
              </span>
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

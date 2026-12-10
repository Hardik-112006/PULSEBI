import { useEffect, useState, type FormEvent } from 'react';
import {
  CheckCircle2,
  Eye,
  Play,
  Plus,
  RefreshCw,
  Trash2,
  Upload,
} from 'lucide-react';
import {
  checkDataSourceConnection,
  createDataSource,
  deleteDataSource,
  deleteDataset,
  fetchDataSources,
  fetchDatasetRuns,
  fetchDatasets,
  importDemoDataset,
  previewDataset,
  runDatasetEtl,
  uploadDataset,
} from '../services/api';
import type {
  DataProcessingRun,
  DataSource,
  Dataset,
  DatasetPreview,
} from '../types/api';

export function DataManagementPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [sources, setSources] = useState<DataSource[]>([]);
  const [file, setFile] = useState<File | null>(null);
  const [datasetName, setDatasetName] = useState('');
  const [uploading, setUploading] = useState(false);

  const [sourceForm, setSourceForm] = useState({
    name: '',
    source_type: 'CSV' as DataSource['source_type'],
    url: '',
  });

  const [preview, setPreview] = useState<DatasetPreview | null>(null);
  const [runs, setRuns] = useState<DataProcessingRun[] | null>(null);
  const [activeDatasetId, setActiveDatasetId] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async () => {
    try {
      const [dsRes, srcRes] = await Promise.all([fetchDatasets(), fetchDataSources()]);
      setDatasets(dsRes.results);
      setSources(srcRes.results);
    } catch {
      setError('Failed to load datasets or data sources.');
    }
  };

  useEffect(() => {
    loadAll();
  }, []);

  const handleUpload = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setUploading(true);
    setError(null);
    setMessage(null);
    try {
      await uploadDataset(file, datasetName || undefined);
      setFile(null);
      setDatasetName('');
      setMessage('Dataset uploaded successfully. Click "Run ETL" to clean and validate.');
      await loadAll();
    } catch {
      setError('Upload failed. Ensure the file is a valid CSV/Excel file under 25 MB.');
    } finally {
      setUploading(false);
    }
  };

  const handleRunEtl = async (id: number) => {
    setError(null);
    setMessage(null);
    try {
      const run = await runDatasetEtl(id, true);
      setMessage(
        `ETL ${run.status}: ${run.rows_processed} rows processed, ${run.rows_dropped} rows dropped.`
      );
      await loadAll();
      const updatedRuns = await fetchDatasetRuns(id);
      setActiveDatasetId(id);
      setRuns(updatedRuns);
    } catch {
      setError('ETL execution failed.');
    }
  };

  const handlePreview = async (id: number) => {
    setError(null);
    try {
      const data = await previewDataset(id, 15, 0);
      setPreview(data);
    } catch {
      setError('Unable to preview dataset.');
    }
  };

  const handleViewRuns = async (id: number) => {
    setError(null);
    try {
      const data = await fetchDatasetRuns(id);
      setActiveDatasetId(id);
      setRuns(data);
    } catch {
      setError('Unable to load ETL run history.');
    }
  };

  const handleDeleteDataset = async (id: number) => {
    await deleteDataset(id);
    if (preview?.dataset_id === id) setPreview(null);
    if (activeDatasetId === id) setRuns(null);
    await loadAll();
  };

  const handleCreateSource = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await createDataSource({
        name: sourceForm.name,
        source_type: sourceForm.source_type,
        connection_metadata: sourceForm.url ? { url: sourceForm.url } : {},
      });
      setSourceForm({ name: '', source_type: 'CSV', url: '' });
      await loadAll();
    } catch {
      setError('Failed to register data source.');
    }
  };

  const handleCheckConnection = async (id: number) => {
    setError(null);
    try {
      const res = await checkDataSourceConnection(id);
      setMessage(`Data source status: ${res.connection_status} — ${res.message}`);
      await loadAll();
    } catch {
      setError('Connection check failed. Verify source metadata.');
      await loadAll();
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Data Management & ETL</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Upload raw CSV/Excel datasets, run automated ETL cleaning, and manage data sources.
        </p>
      </div>

      {message && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-sm text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300">
          {message}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* NovaMart Demo Quick Import */}
      <div className="rounded-xl border border-indigo-200 bg-indigo-50/40 p-4 dark:border-indigo-900/60 dark:bg-indigo-950/20">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <p className="text-sm font-semibold">NovaMart Retail Demo Datasets</p>
            <p className="text-xs text-slate-600 dark:text-slate-400">
              Import and automatically clean NovaMart Retail sample files for immediate BI & ML testing.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            {[
              'sales_transactions.csv',
              'products.csv',
              'customers.csv',
              'quarterly_targets.csv',
              'inventory_snapshot.csv',
            ].map((fname) => (
              <button
                key={fname}
                type="button"
                onClick={async () => {
                  setError(null);
                  try {
                    const ds = await importDemoDataset(fname);
                    setMessage(`Imported & cleaned "${ds.name}".`);
                    await loadAll();
                  } catch {
                    setError(`Failed to import ${fname}.`);
                  }
                }}
                className="rounded-lg border border-indigo-300 bg-white px-3 py-1.5 text-xs font-semibold text-indigo-700 hover:bg-indigo-50 dark:border-indigo-800 dark:bg-slate-900 dark:text-indigo-300"
              >
                + {fname}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Upload Dataset */}
      <form
        onSubmit={handleUpload}
        className="flex flex-wrap items-end gap-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="min-w-[200px] flex-1">
          <label className="block text-xs font-semibold uppercase text-slate-500">
            Dataset Name (optional)
          </label>
          <input
            type="text"
            value={datasetName}
            onChange={(e) => setDatasetName(e.target.value)}
            placeholder="Q1 Retail Sales"
            className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
        </div>
        <div className="min-w-[220px] flex-1">
          <label className="block text-xs font-semibold uppercase text-slate-500">
            CSV or Excel File
          </label>
          <input
            type="file"
            accept=".csv,.xlsx,.xls"
            required
            onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            className="mt-1.5 w-full text-sm text-slate-600 file:mr-3 file:rounded-lg file:border-0 file:bg-indigo-50 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-indigo-700 dark:text-slate-300"
          />
        </div>
        <button
          type="submit"
          disabled={uploading || !file}
          className="inline-flex items-center gap-2 rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          <Upload className="h-4 w-4" />
          {uploading ? 'Uploading...' : 'Upload Dataset'}
        </button>
      </form>

      {/* Datasets Table */}
      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <div className="border-b border-slate-200 px-5 py-4 dark:border-slate-800">
          <h2 className="text-base font-semibold">Uploaded Datasets</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
              <tr>
                <th className="px-5 py-3">Name</th>
                <th className="px-5 py-3">Format</th>
                <th className="px-5 py-3">Rows × Cols</th>
                <th className="px-5 py-3">Status</th>
                <th className="px-5 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {datasets.map((ds) => (
                <tr key={ds.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/40">
                  <td className="px-5 py-3 font-medium">{ds.name}</td>
                  <td className="px-5 py-3">{ds.file_format}</td>
                  <td className="px-5 py-3">
                    {ds.row_count ?? 0} × {ds.column_count ?? 0}
                  </td>
                  <td className="px-5 py-3">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${
                        ds.processing_status === 'COMPLETED'
                          ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                          : ds.processing_status === 'FAILED'
                            ? 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300'
                            : 'bg-amber-50 text-amber-700 dark:bg-amber-950/60 dark:text-amber-300'
                      }`}
                    >
                      {ds.processing_status}
                    </span>
                  </td>
                  <td className="px-5 py-3">
                    <div className="flex justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => handleRunEtl(ds.id)}
                        title="Run ETL"
                        className="inline-flex items-center gap-1 rounded-md bg-indigo-50 px-2.5 py-1 text-xs font-semibold text-indigo-700 hover:bg-indigo-100 dark:bg-indigo-950/60 dark:text-indigo-300"
                      >
                        <Play className="h-3.5 w-3.5" /> Run ETL
                      </button>
                      <button
                        type="button"
                        onClick={() => handlePreview(ds.id)}
                        title="Preview records"
                        className="rounded-md border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300"
                      >
                        <Eye className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleViewRuns(ds.id)}
                        title="ETL History"
                        className="rounded-md border border-slate-200 p-1.5 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDeleteDataset(ds.id)}
                        title="Delete dataset"
                        className="rounded-md border border-slate-200 p-1.5 text-rose-600 hover:bg-rose-50 dark:border-slate-700"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {datasets.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-5 py-8 text-center text-slate-500">
                    No datasets uploaded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Preview Panel */}
      {preview && (
        <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3 dark:border-slate-800">
            <h3 className="text-sm font-semibold">
              Dataset Preview (showing {preview.records.length} of {preview.total_rows} rows)
            </h3>
            <button
              type="button"
              onClick={() => setPreview(null)}
              className="text-xs text-slate-500 hover:text-slate-900"
            >
              Close
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 dark:bg-slate-800">
                <tr>
                  {preview.columns.map((col) => (
                    <th key={col} className="px-4 py-2 font-semibold">
                      {col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
                {preview.records.map((row, idx) => (
                  <tr key={idx}>
                    {preview.columns.map((col) => (
                      <td key={col} className="px-4 py-2 whitespace-nowrap">
                        {String(row[col] ?? '—')}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ETL Run History */}
      {runs && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-semibold">ETL Processing History (Dataset #{activeDatasetId})</h3>
            <button
              type="button"
              onClick={() => setRuns(null)}
              className="text-xs text-slate-500"
            >
              Close
            </button>
          </div>
          <div className="mt-3 space-y-2">
            {runs.map((run) => (
              <div
                key={run.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 bg-slate-50 px-4 py-2.5 text-xs dark:border-slate-800 dark:bg-slate-800/50"
              >
                <span className="font-semibold">
                  Run #{run.id} — {run.status}
                </span>
                <span>
                  Processed: {run.rows_processed} | Dropped: {run.rows_dropped}
                </span>
                {run.error_message && (
                  <span className="text-rose-600 dark:text-rose-400">{run.error_message}</span>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Data Sources */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-semibold">Registered Data Sources</h2>
        <form onSubmit={handleCreateSource} className="mt-4 flex flex-wrap gap-3">
          <input
            type="text"
            required
            placeholder="Source name"
            value={sourceForm.name}
            onChange={(e) => setSourceForm({ ...sourceForm, name: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <select
            value={sourceForm.source_type}
            onChange={(e) =>
              setSourceForm({
                ...sourceForm,
                source_type: e.target.value as DataSource['source_type'],
              })
            }
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          >
            <option value="CSV">CSV</option>
            <option value="EXCEL">Excel</option>
            <option value="REST_API">REST API</option>
            <option value="DATABASE">Database</option>
          </select>
          {sourceForm.source_type === 'REST_API' && (
            <input
              type="url"
              placeholder="https://api.example.com/sales"
              value={sourceForm.url}
              onChange={(e) => setSourceForm({ ...sourceForm, url: e.target.value })}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
            />
          )}
          <button
            type="submit"
            className="inline-flex items-center gap-1.5 rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 dark:bg-indigo-600"
          >
            <Plus className="h-4 w-4" /> Add Source
          </button>
        </form>

        <div className="mt-4 divide-y divide-slate-200 dark:divide-slate-800">
          {sources.map((src) => (
            <div key={src.id} className="flex flex-wrap items-center justify-between gap-3 py-3 text-sm">
              <div>
                <p className="font-medium">{src.name}</p>
                <p className="text-xs text-slate-500">
                  {src.source_type} • Status: {src.connection_status}
                </p>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => handleCheckConnection(src.id)}
                  className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-2.5 py-1 text-xs font-medium hover:bg-slate-100 dark:border-slate-700 dark:hover:bg-slate-800"
                >
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Check
                </button>
                <button
                  type="button"
                  onClick={async () => {
                    await deleteDataSource(src.id);
                    await loadAll();
                  }}
                  className="rounded-md border border-slate-200 p-1.5 text-rose-600 hover:bg-rose-50 dark:border-slate-700"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

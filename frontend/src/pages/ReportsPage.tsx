import { useEffect, useState, type FormEvent } from 'react';
import { Download, FilePlus2 } from 'lucide-react';
import {
  downloadReportBlob,
  fetchDatasets,
  fetchReports,
  generateReport,
} from '../services/api';
import type { Dataset, ReportItem } from '../types/api';

export function ReportsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [form, setForm] = useState({
    dataset: 0,
    title: '',
    report_type: 'KPI_REPORT',
    file_format: 'CSV' as 'CSV' | 'EXCEL' | 'JSON',
  });
  const [downloadingId, setDownloadingId] = useState<number | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    const [dsRes, repRes] = await Promise.all([fetchDatasets(), fetchReports()]);
    setDatasets(dsRes.results);
    setReports(repRes.results);
    if (dsRes.results.length > 0 && form.dataset === 0) {
      setForm((prev) => ({ ...prev, dataset: dsRes.results[0].id }));
    }
  };

  useEffect(() => {
    loadData().catch(() => setError('Failed to load reports.'));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleGenerate = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      await generateReport(form);
      setForm((prev) => ({ ...prev, title: '' }));
      setMessage('Report generated successfully.');
      await loadData();
    } catch {
      setError('Failed to generate report. Verify dataset and permissions.');
    }
  };

  const handleDownload = async (report: ReportItem) => {
    setError(null);
    setMessage(null);
    setDownloadingId(report.id);
    try {
      const { blob, filename } = await downloadReportBlob(report.id);
      const extMap: Record<string, string> = {
        CSV: 'csv',
        EXCEL: 'xlsx',
        JSON: 'json',
      };
      const ext = extMap[report.file_format] || report.file_format.toLowerCase();
      const dateStr = new Date(report.created_at).toISOString().slice(0, 10);
      const fallbackName = `${report.title.trim().replace(/[^A-Za-z0-9_-]+/g, '_').toLowerCase()}_${dateStr}.${ext}`;
      const downloadName = filename || fallbackName;

      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', downloadName);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      setTimeout(() => URL.revokeObjectURL(url), 1000);

      setMessage(`Download started for "${downloadName}".`);
    } catch {
      setError(
        `Failed to download "${report.title}". The export file may be missing or unauthorized.`
      );
    } finally {
      setDownloadingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Automated Reports & Exports</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Generate and download KPI summaries in CSV, Excel (.xlsx), or JSON format.
        </p>
      </div>

      {message && (
        <div
          role="status"
          className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-sm text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300"
        >
          {message}
        </div>
      )}
      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300"
        >
          {error}
        </div>
      )}

      <form
        onSubmit={handleGenerate}
        className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-2 lg:grid-cols-5"
      >
        <select
          aria-label="Report dataset"
          value={form.dataset}
          onChange={(e) => setForm({ ...form, dataset: Number(e.target.value) })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        >
          {datasets.map((ds) => (
            <option key={ds.id} value={ds.id}>
              {ds.name}
            </option>
          ))}
        </select>
        <input
          type="text"
          required
          placeholder="Report title (e.g. Company Sales Export)"
          value={form.title}
          onChange={(e) => setForm({ ...form, title: e.target.value })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <select
          aria-label="Report type"
          value={form.report_type}
          onChange={(e) => setForm({ ...form, report_type: e.target.value })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        >
          <option value="KPI_REPORT">KPI Report</option>
          <option value="EXECUTIVE_SUMMARY">Executive Summary</option>
          <option value="FORECAST_REPORT">Forecast Report</option>
        </select>
        <select
          aria-label="Export format"
          value={form.file_format}
          onChange={(e) =>
            setForm({ ...form, file_format: e.target.value as 'CSV' | 'EXCEL' | 'JSON' })
          }
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        >
          <option value="CSV">CSV (.csv)</option>
          <option value="EXCEL">Excel (.xlsx)</option>
          <option value="JSON">JSON (.json)</option>
        </select>
        <button
          type="submit"
          disabled={datasets.length === 0}
          className="inline-flex items-center justify-center gap-2 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
        >
          <FilePlus2 className="h-4 w-4" /> Generate
        </button>
      </form>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <table className="w-full text-left text-sm">
          <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
            <tr>
              <th className="px-5 py-3">Title</th>
              <th className="px-5 py-3">Type</th>
              <th className="px-5 py-3">Format</th>
              <th className="px-5 py-3">Created</th>
              <th className="px-5 py-3 text-right">Download</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
            {reports.map((rep) => (
              <tr key={rep.id}>
                <td className="px-5 py-3 font-medium">{rep.title}</td>
                <td className="px-5 py-3">{rep.report_type}</td>
                <td className="px-5 py-3">{rep.file_format}</td>
                <td className="px-5 py-3 text-xs text-slate-500">
                  {new Date(rep.created_at).toLocaleString()}
                </td>
                <td className="px-5 py-3 text-right">
                  <button
                    type="button"
                    disabled={downloadingId === rep.id}
                    onClick={() => handleDownload(rep)}
                    className="inline-flex items-center gap-1 rounded-md border border-slate-200 px-3 py-1 text-xs font-medium hover:bg-slate-100 disabled:opacity-60 dark:border-slate-700 dark:hover:bg-slate-800"
                  >
                    <Download className="h-3.5 w-3.5" />
                    {downloadingId === rep.id ? 'Downloading...' : 'Export'}
                  </button>
                </td>
              </tr>
            ))}
            {reports.length === 0 && (
              <tr>
                <td colSpan={5} className="px-5 py-8 text-center text-slate-500">
                  No reports generated yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

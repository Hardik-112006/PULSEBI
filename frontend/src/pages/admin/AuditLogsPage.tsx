import { useEffect, useRef, useState } from 'react';
import { toPng } from 'html-to-image';
import { Download, FileSpreadsheet, ImageDown } from 'lucide-react';
import { PlotlyChart } from '../../components/PlotlyChart';
import { useTheme } from '../../context/ThemeContext';
import { exportAuditLogsBlob, fetchAuditLogs } from '../../services/api';
import type { AuditLogItem } from '../../types/api';

export function AuditLogsPage() {
  const { theme } = useTheme();
  const auditReportRef = useRef<HTMLDivElement | null>(null);

  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [actionFilter, setActionFilter] = useState('');
  const [entityFilter, setEntityFilter] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  const [exporting, setExporting] = useState<'png' | 'csv' | 'xlsx' | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setError(null);
    fetchAuditLogs({
      action: actionFilter || undefined,
      entity: entityFilter || undefined,
      start_date: startDate || undefined,
      end_date: endDate || undefined,
    })
      .then((res) => setLogs(res.results))
      .catch(() => setError('Failed to load audit logs.'));
  }, [actionFilter, entityFilter, startDate, endDate]);

  const handleExportFile = async (format: 'csv' | 'xlsx') => {
    setError(null);
    setMessage(null);
    setExporting(format);
    try {
      const { blob, filename } = await exportAuditLogsBlob({
        export_format: format,
        action: actionFilter || undefined,
        entity: entityFilter || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
      });
      const dateStamp = new Date().toISOString().slice(0, 10);
      const downloadName = filename || `audit_logs_${dateStamp}.${format}`;
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', downloadName);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setMessage(`Audit logs exported as "${downloadName}".`);
    } catch {
      setError(`Failed to export audit logs as ${format.toUpperCase()}.`);
    } finally {
      setExporting(null);
    }
  };

  const handleExportPng = async () => {
    if (!auditReportRef.current) return;
    setError(null);
    setMessage(null);
    setExporting('png');
    try {
      await new Promise((resolve) => setTimeout(resolve, 120));
      const dataUrl = await toPng(auditReportRef.current, {
        pixelRatio: 2,
        cacheBust: true,
        backgroundColor: theme === 'dark' ? '#020617' : '#ffffff',
      });
      const dateStamp = new Date().toISOString().slice(0, 10);
      const filename = `audit_logs_${dateStamp}.png`;
      const link = document.createElement('a');
      link.href = dataUrl;
      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      setMessage(`Audit logs image exported as "${filename}".`);
    } catch {
      setError('Failed to capture audit logs PNG image.');
    } finally {
      setExporting(null);
    }
  };

  const actionCounts = logs.reduce<Record<string, number>>((acc, item) => {
    acc[item.action] = (acc[item.action] || 0) + 1;
    return acc;
  }, {});

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">System Audit Logs</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Immutable security and operational activity trail with filtered PNG, CSV, and XLSX exports.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            disabled={exporting !== null}
            onClick={handleExportPng}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold hover:bg-slate-100 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800"
          >
            <ImageDown className="h-3.5 w-3.5" />
            {exporting === 'png' ? 'Exporting PNG...' : 'Export PNG'}
          </button>
          <button
            type="button"
            disabled={exporting !== null}
            onClick={() => handleExportFile('csv')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold hover:bg-slate-100 disabled:opacity-60 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800"
          >
            <Download className="h-3.5 w-3.5" />
            {exporting === 'csv' ? 'Exporting CSV...' : 'Export CSV'}
          </button>
          <button
            type="button"
            disabled={exporting !== null}
            onClick={() => handleExportFile('xlsx')}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-xs font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <FileSpreadsheet className="h-3.5 w-3.5" />
            {exporting === 'xlsx' ? 'Exporting XLSX...' : 'Export XLSX'}
          </button>
        </div>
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

      {/* Filters */}
      <div className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-2 lg:grid-cols-4">
        <select
          aria-label="Filter by action"
          value={actionFilter}
          onChange={(e) => setActionFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        >
          <option value="">All Actions</option>
          <option value="LOGIN">Login</option>
          <option value="LOGOUT">Logout</option>
          <option value="CREATE">Create</option>
          <option value="UPDATE">Update</option>
          <option value="DELETE">Delete</option>
          <option value="UPLOAD">Upload</option>
          <option value="ETL_RUN">ETL Run</option>
          <option value="ANALYTICS_RUN">Analytics Run</option>
          <option value="REPORT_GENERATE">Report Generate</option>
        </select>
        <input
          type="text"
          aria-label="Filter by module"
          placeholder="Module / Entity (e.g. Dataset)"
          value={entityFilter}
          onChange={(e) => setEntityFilter(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          type="date"
          aria-label="Start date"
          value={startDate}
          onChange={(e) => setStartDate(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          type="date"
          aria-label="End date"
          value={endDate}
          onChange={(e) => setEndDate(e.target.value)}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
      </div>

      {/* Exportable Report Container */}
      <div
        ref={auditReportRef}
        data-testid="audit-logs-export-container"
        className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-3 dark:border-slate-800">
          <div>
            <h2 className="text-base font-semibold">Audit Activity Report ({logs.length} records)</h2>
            <p className="text-xs text-slate-500">
              Action: {actionFilter || 'All'} • Module: {entityFilter || 'All'} • Date:{' '}
              {startDate || 'Any'} to {endDate || 'Any'}
            </p>
          </div>
        </div>

        {Object.keys(actionCounts).length > 0 && (
          <PlotlyChart
            className="h-52 w-full"
            data={[
              {
                x: Object.keys(actionCounts),
                y: Object.values(actionCounts),
                type: 'bar',
                marker: { color: '#4f46e5' },
              },
            ]}
          />
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="bg-slate-50 text-xs uppercase text-slate-500 dark:bg-slate-800/60 dark:text-slate-400">
              <tr>
                <th className="px-4 py-3">Timestamp</th>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Module / Entity</th>
                <th className="px-4 py-3">Details</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 dark:divide-slate-800">
              {logs.map((log) => (
                <tr key={log.id}>
                  <td className="px-4 py-3 text-xs text-slate-500 whitespace-nowrap">
                    {new Date(log.timestamp).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 font-medium">{log.username || 'system'}</td>
                  <td className="px-4 py-3">
                    <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-semibold dark:bg-slate-800">
                      {log.action}
                    </span>
                  </td>
                  <td className="px-4 py-3">
                    {log.entity} {log.entity_id ? `#${log.entity_id}` : ''}
                  </td>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {log.metadata && Object.keys(log.metadata).length > 0
                      ? JSON.stringify(log.metadata)
                      : '—'}
                  </td>
                </tr>
              ))}
              {logs.length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-slate-500">
                    No audit log entries match the active filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

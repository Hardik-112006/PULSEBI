import { useEffect, useRef, useState, type FormEvent } from 'react';
import { toPng } from 'html-to-image';
import {
  DollarSign,
  Download,
  FilePlus2,
  ImageDown,
  ShoppingCart,
  TrendingUp,
  Users,
  Wallet,
} from 'lucide-react';
import { KPICard } from '../components/KPICard';
import { PlotlyChart } from '../components/PlotlyChart';
import { useTheme } from '../context/ThemeContext';
import {
  downloadReportBlob,
  fetchDatasetKPIs,
  fetchDatasetPredictions,
  fetchDatasets,
  fetchReports,
  generateReport,
} from '../services/api';
import type {
  AIAnalyticsRun,
  Dataset,
  DatasetKPIResponse,
  ReportItem,
} from '../types/api';

function formatCurrency(val: number | null | undefined) {
  if (val === null || val === undefined) return null;
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 2,
  }).format(val);
}

export function ReportsPage() {
  const { theme } = useTheme();
  const reportPreviewRef = useRef<HTMLDivElement | null>(null);

  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [reports, setReports] = useState<ReportItem[]>([]);
  const [form, setForm] = useState({
    dataset: 0,
    title: '',
    report_type: 'KPI_REPORT',
    file_format: 'CSV' as 'CSV' | 'EXCEL' | 'JSON',
  });
  const [kpiData, setKpiData] = useState<DatasetKPIResponse | null>(null);
  const [predictions, setPredictions] = useState<AIAnalyticsRun[]>([]);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [downloadingId, setDownloadingId] = useState<number | null>(null);
  const [capturingImage, setCapturingImage] = useState(false);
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

  useEffect(() => {
    if (!form.dataset) return;
    setPreviewLoading(true);
    Promise.all([
      fetchDatasetKPIs(form.dataset),
      fetchDatasetPredictions(form.dataset),
    ])
      .then(([kpis, preds]) => {
        setKpiData(kpis);
        setPredictions(preds.predictions);
      })
      .catch(() => {
        setKpiData(null);
        setPredictions([]);
      })
      .finally(() => setPreviewLoading(false));
  }, [form.dataset]);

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

  const handleDownloadAsImage = async () => {
    if (!reportPreviewRef.current || !kpiData) return;
    setError(null);
    setMessage(null);
    setCapturingImage(true);

    try {
      // Allow Plotly charts to settle before capturing
      await new Promise((resolve) => setTimeout(resolve, 150));

      const dataUrl = await toPng(reportPreviewRef.current, {
        pixelRatio: 2,
        cacheBust: true,
        backgroundColor: theme === 'dark' ? '#020617' : '#ffffff',
      });

      const labelMap: Record<string, string> = {
        KPI_REPORT: 'KPI_Report',
        EXECUTIVE_SUMMARY: 'Summary_Report',
        FORECAST_REPORT: 'Forecast_Report',
      };
      const prefix = labelMap[form.report_type] || 'BI_Report';
      const dateStamp = new Date().toISOString().slice(0, 10);
      const filename = `${prefix}_${dateStamp}.png`;

      const link = document.createElement('a');
      link.href = dataUrl;
      link.setAttribute('download', filename);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);

      setMessage(`Report image downloaded as "${filename}".`);
    } catch {
      setError('Failed to capture report image. Ensure charts are visible and try again.');
    } finally {
      setCapturingImage(false);
    }
  };

  const reportHeadingMap: Record<string, string> = {
    KPI_REPORT: 'KPI Performance Report',
    EXECUTIVE_SUMMARY: 'Executive Summary Report',
    FORECAST_REPORT: 'Sales & Revenue Forecast Report',
  };

  const latestForecast = predictions[0];
  const historicalSeries = Array.isArray(latestForecast?.results?.historical)
    ? (latestForecast.results.historical as Array<{ period: string; value: number }>)
    : kpiData?.monthly_performance.map((m) => ({ period: m.period, value: m.revenue })) ?? [];
  const forecastSeries = Array.isArray(latestForecast?.results?.forecast)
    ? (latestForecast.results.forecast as Array<{ period: string; value: number }>)
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Automated Reports & Exports</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Generate CSV, Excel, or JSON exports and download live visual reports as high-resolution PNG images.
          </p>
        </div>
        <button
          type="button"
          disabled={!kpiData || capturingImage || previewLoading}
          onClick={handleDownloadAsImage}
          className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-slate-800 disabled:opacity-60 dark:bg-indigo-600 dark:hover:bg-indigo-700"
        >
          <ImageDown className="h-4 w-4" />
          {capturingImage ? 'Capturing Image...' : 'Download as Image'}
        </button>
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

      {/* Live Rendered Report Preview (captured by Download as Image) */}
      {kpiData && (
        <div
          ref={reportPreviewRef}
          data-testid="live-report-preview"
          className="space-y-6 rounded-2xl border border-slate-200 bg-white p-6 shadow-xs dark:border-slate-800 dark:bg-slate-900"
        >
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 pb-4 dark:border-slate-800">
            <div>
              <p className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
                PW Pulse BI — Visual Report
              </p>
              <h2 className="mt-1 text-xl font-bold">
                {reportHeadingMap[form.report_type] || 'Business Intelligence Report'}
              </h2>
              <p className="text-xs text-slate-500">
                Dataset: {kpiData.dataset_name} • {kpiData.row_count} net records • Generated{' '}
                {new Date().toISOString().slice(0, 10)}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <KPICard
              title="Total Revenue"
              value={formatCurrency(kpiData.kpis.total_revenue)}
              growthPct={kpiData.kpis.revenue_growth_pct}
              icon={DollarSign}
            />
            <KPICard
              title="Total Orders"
              value={kpiData.kpis.total_orders.toLocaleString()}
              growthPct={kpiData.kpis.order_growth_pct}
              icon={ShoppingCart}
            />
            <KPICard
              title="Total Customers"
              value={kpiData.kpis.customer_count?.toLocaleString() ?? null}
              icon={Users}
            />
            <KPICard
              title="Total Profit"
              value={formatCurrency(kpiData.kpis.profit)}
              subtitle={
                kpiData.kpis.profit_margin !== null
                  ? `Margin: ${kpiData.kpis.profit_margin}%`
                  : undefined
              }
              icon={Wallet}
            />
          </div>

          {form.report_type === 'KPI_REPORT' && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <div className="rounded-xl border border-slate-100 p-4 dark:border-slate-800">
                <h3 className="text-sm font-semibold">Monthly Revenue Trend</h3>
                <PlotlyChart
                  data={[
                    {
                      x: kpiData.monthly_performance.map((m) => m.period),
                      y: kpiData.monthly_performance.map((m) => m.revenue),
                      type: 'scatter',
                      mode: 'lines+markers',
                      name: 'Revenue',
                      line: { color: '#4f46e5', width: 3 },
                    },
                  ]}
                />
              </div>
              <div className="rounded-xl border border-slate-100 p-4 dark:border-slate-800">
                <h3 className="text-sm font-semibold">Top Products by Revenue</h3>
                <PlotlyChart
                  data={[
                    {
                      x: kpiData.product_performance.map((p) => p.product),
                      y: kpiData.product_performance.map((p) => p.revenue),
                      type: 'bar',
                      name: 'Revenue',
                      marker: { color: '#10b981' },
                    },
                  ]}
                />
              </div>
            </div>
          )}

          {form.report_type === 'EXECUTIVE_SUMMARY' && (
            <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
              <div className="rounded-xl border border-slate-100 p-4 dark:border-slate-800">
                <h3 className="text-sm font-semibold">Quarterly Revenue Comparison</h3>
                <PlotlyChart
                  data={[
                    {
                      x: (kpiData.quarterly_performance ?? []).map((q) => q.period),
                      y: (kpiData.quarterly_performance ?? []).map((q) => q.total_revenue ?? 0),
                      type: 'bar',
                      name: 'Quarterly Revenue',
                      marker: { color: '#4f46e5' },
                    },
                  ]}
                />
              </div>
              <div className="rounded-xl border border-slate-100 p-4 dark:border-slate-800">
                <h3 className="text-sm font-semibold">Category Revenue Share</h3>
                <PlotlyChart
                  data={[
                    {
                      labels: kpiData.category_breakdown.map((c) => c.category),
                      values: kpiData.category_breakdown.map((c) => c.revenue),
                      type: 'pie',
                      hole: 0.4,
                    },
                  ]}
                />
              </div>
            </div>
          )}

          {form.report_type === 'FORECAST_REPORT' && (
            <div className="rounded-xl border border-slate-100 p-4 dark:border-slate-800">
              <div className="flex items-center justify-between">
                <h3 className="flex items-center gap-2 text-sm font-semibold">
                  <TrendingUp className="h-4 w-4 text-indigo-600" />
                  Historical Actuals vs. ML Forecast
                </h3>
                {latestForecast && (
                  <span className="text-xs text-slate-500">
                    Model: {latestForecast.model_name} • RMSE: {latestForecast.metrics?.RMSE ?? 'N/A'}
                  </span>
                )}
              </div>
              <PlotlyChart
                data={[
                  {
                    x: historicalSeries.map((h) => h.period),
                    y: historicalSeries.map((h) => h.value),
                    type: 'scatter',
                    mode: 'lines+markers',
                    name: 'Historical Actuals',
                    line: { color: '#4f46e5', width: 3 },
                  },
                  ...(forecastSeries.length > 0
                    ? [
                        {
                          x: forecastSeries.map((f) => f.period),
                          y: forecastSeries.map((f) => f.value),
                          type: 'scatter',
                          mode: 'lines+markers',
                          name: 'ML Forecast',
                          line: { color: '#f59e0b', width: 3, dash: 'dash' },
                        },
                      ]
                    : []),
                ]}
              />
            </div>
          )}
        </div>
      )}

      {/* Generated Reports Table */}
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

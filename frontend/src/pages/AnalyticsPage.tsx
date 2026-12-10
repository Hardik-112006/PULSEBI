import { useEffect, useState, type FormEvent } from 'react';
import { Download, Filter, RotateCcw } from 'lucide-react';
import { DatasetSelector } from '../components/DatasetSelector';
import { PlotlyChart } from '../components/PlotlyChart';
import {
  fetchDatasetChartBlob,
  fetchDatasetKPIs,
  fetchDatasetQuarterly,
  fetchDatasets,
} from '../services/api';
import type {
  Dataset,
  DatasetKPIResponse,
  QuarterlyAnalyticsResponse,
} from '../types/api';

export function AnalyticsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [filters, setFilters] = useState({
    year: '',
    quarter: '',
    month: '',
    region: '',
    category: '',
    product: '',
    start_date: '',
    end_date: '',
  });
  const [kpiData, setKpiData] = useState<DatasetKPIResponse | null>(null);
  const [quarterlyData, setQuarterlyData] = useState<QuarterlyAnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDatasets()
      .then((res) => {
        setDatasets(res.results);
        if (res.results.length > 0) setSelectedId(res.results[0].id);
      })
      .catch(() => setError('Unable to load datasets.'));
  }, []);

  const loadAnalytics = (datasetId: number, activeFilters = filters) => {
    setLoading(true);
    setError(null);
    Promise.all([
      fetchDatasetKPIs(datasetId, {
        year: activeFilters.year || undefined,
        quarter: activeFilters.quarter || undefined,
        month: activeFilters.month || undefined,
        region: activeFilters.region || undefined,
        category: activeFilters.category || undefined,
        product: activeFilters.product || undefined,
        start_date: activeFilters.start_date || undefined,
        end_date: activeFilters.end_date || undefined,
      }),
      fetchDatasetQuarterly(datasetId, {
        year: activeFilters.year || undefined,
        category: activeFilters.category || undefined,
        region: activeFilters.region || undefined,
      }),
    ])
      .then(([kpis, qtr]) => {
        setKpiData(kpis);
        setQuarterlyData(qtr);
      })
      .catch(() => setError('Failed to load analytics for selected filters.'))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    if (selectedId) {
      loadAnalytics(selectedId);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedId]);

  const handleApplyFilters = (e: FormEvent) => {
    e.preventDefault();
    if (selectedId) loadAnalytics(selectedId, filters);
  };

  const handleReset = () => {
    const empty = {
      year: '',
      quarter: '',
      month: '',
      region: '',
      category: '',
      product: '',
      start_date: '',
      end_date: '',
    };
    setFilters(empty);
    if (selectedId) loadAnalytics(selectedId, empty);
  };

  const handleDownloadStaticChart = async (type: 'monthly' | 'quarterly') => {
    if (!selectedId) return;
    const blob = await fetchDatasetChartBlob(selectedId, type);
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `dataset_${selectedId}_${type}_chart.png`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Company Business Analytics</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Quarterly Q1–Q4 comparisons, regional & category breakdowns, and profitability trends.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <DatasetSelector
            datasets={datasets}
            selectedId={selectedId}
            onChange={setSelectedId}
          />
          <button
            type="button"
            disabled={!selectedId}
            onClick={() => handleDownloadStaticChart('quarterly')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs font-semibold hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900"
          >
            <Download className="h-3.5 w-3.5" /> Export PNG Chart
          </button>
        </div>
      </div>

      {/* Filter Bar */}
      <form
        onSubmit={handleApplyFilters}
        className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-2 lg:grid-cols-4"
      >
        <input
          type="number"
          placeholder="Year (e.g. 2026)"
          value={filters.year}
          onChange={(e) => setFilters({ ...filters, year: e.target.value })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <select
          aria-label="Quarter"
          value={filters.quarter}
          onChange={(e) => setFilters({ ...filters, quarter: e.target.value })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        >
          <option value="">All Quarters</option>
          <option value="Q1">Q1 (Jan–Mar)</option>
          <option value="Q2">Q2 (Apr–Jun)</option>
          <option value="Q3">Q3 (Jul–Sep)</option>
          <option value="Q4">Q4 (Oct–Dec)</option>
        </select>
        <input
          type="text"
          placeholder="Region (e.g. North)"
          value={filters.region}
          onChange={(e) => setFilters({ ...filters, region: e.target.value })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          type="text"
          placeholder="Category (e.g. Electronics)"
          value={filters.category}
          onChange={(e) => setFilters({ ...filters, category: e.target.value })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          type="date"
          value={filters.start_date}
          onChange={(e) => setFilters({ ...filters, start_date: e.target.value })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          type="date"
          value={filters.end_date}
          onChange={(e) => setFilters({ ...filters, end_date: e.target.value })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <input
          type="text"
          placeholder="Product"
          value={filters.product}
          onChange={(e) => setFilters({ ...filters, product: e.target.value })}
          className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
        />
        <div className="flex gap-2">
          <button
            type="submit"
            className="flex flex-1 items-center justify-center gap-1.5 rounded-lg bg-indigo-600 px-3 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            <Filter className="h-4 w-4" /> Apply
          </button>
          <button
            type="button"
            onClick={handleReset}
            title="Reset filters"
            className="rounded-lg border border-slate-300 p-2 text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
          >
            <RotateCcw className="h-4 w-4" />
          </button>
        </div>
      </form>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">
          {error}
        </div>
      )}

      {/* Quarterly Comparisons */}
      {!loading && quarterlyData && quarterlyData.quarters.length > 0 && (
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
          <h2 className="text-base font-semibold">Quarterly Performance & Comparisons</h2>
          <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
            {quarterlyData.quarters.map((q) => (
              <div
                key={q.period}
                className="rounded-lg border border-slate-100 bg-slate-50 p-3.5 dark:border-slate-800 dark:bg-slate-800/50"
              >
                <p className="text-xs font-bold text-indigo-600">{q.period}</p>
                <p className="mt-1 text-lg font-bold">
                  ${(q.total_revenue ?? 0).toLocaleString()}
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Orders: {q.total_orders} • Profit: ${(q.profit ?? 0).toLocaleString()}
                </p>
                {q.revenue_growth_pct !== null && (
                  <p
                    className={`mt-1 text-xs font-semibold ${
                      q.revenue_growth_pct >= 0 ? 'text-emerald-600' : 'text-rose-600'
                    }`}
                  >
                    QoQ: {q.revenue_growth_pct >= 0 ? '+' : ''}
                    {q.revenue_growth_pct}%
                  </p>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {!loading && kpiData && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-base font-semibold">Sales vs. Revenue Monthly Trend</h2>
            {kpiData.monthly_performance.length > 0 ? (
              <PlotlyChart
                data={[
                  {
                    x: kpiData.monthly_performance.map((m) => m.period),
                    y: kpiData.monthly_performance.map((m) => m.revenue),
                    type: 'scatter',
                    mode: 'lines+markers',
                    name: 'Revenue ($)',
                    line: { color: '#4f46e5', width: 3 },
                  },
                ]}
              />
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">No monthly data for filters.</p>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-base font-semibold">Regional Revenue & Profit</h2>
            {kpiData.regional_breakdown && kpiData.regional_breakdown.length > 0 ? (
              <PlotlyChart
                data={[
                  {
                    x: kpiData.regional_breakdown.map((r) => r.region),
                    y: kpiData.regional_breakdown.map((r) => r.revenue),
                    type: 'bar',
                    name: 'Revenue',
                    marker: { color: '#4f46e5' },
                  },
                  {
                    x: kpiData.regional_breakdown.map((r) => r.region),
                    y: kpiData.regional_breakdown.map((r) => r.profit ?? 0),
                    type: 'bar',
                    name: 'Profit',
                    marker: { color: '#10b981' },
                  },
                ]}
              />
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">
                Region column not present in dataset.
              </p>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-base font-semibold">Category Revenue Share</h2>
            {kpiData.category_breakdown.length > 0 ? (
              <PlotlyChart
                data={[
                  {
                    labels: kpiData.category_breakdown.map((c) => c.category),
                    values: kpiData.category_breakdown.map((c) => c.revenue),
                    type: 'pie',
                    hole: 0.45,
                  },
                ]}
              />
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">Category unavailable.</p>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <h2 className="text-base font-semibold">Top Performing Products</h2>
            {kpiData.product_performance.length > 0 ? (
              <PlotlyChart
                data={[
                  {
                    x: kpiData.product_performance.map((p) => p.product),
                    y: kpiData.product_performance.map((p) => p.revenue),
                    type: 'bar',
                    marker: { color: '#6366f1' },
                  },
                ]}
              />
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">Product data unavailable.</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

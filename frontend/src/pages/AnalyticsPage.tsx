import { useEffect, useState, type FormEvent } from 'react';
import { Filter, RotateCcw } from 'lucide-react';
import { DatasetSelector } from '../components/DatasetSelector';
import { PlotlyChart } from '../components/PlotlyChart';
import {
  fetchDatasetKPIs,
  fetchDatasets,
  fetchDatasetTrends,
} from '../services/api';
import type { Dataset, DatasetKPIResponse, TrendResponse } from '../types/api';

export function AnalyticsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [filters, setFilters] = useState({
    start_date: '',
    end_date: '',
    category: '',
    product: '',
  });
  const [kpiData, setKpiData] = useState<DatasetKPIResponse | null>(null);
  const [trendData, setTrendData] = useState<TrendResponse | null>(null);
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
        start_date: activeFilters.start_date || undefined,
        end_date: activeFilters.end_date || undefined,
        category: activeFilters.category || undefined,
        product: activeFilters.product || undefined,
      }),
      fetchDatasetTrends(datasetId),
    ])
      .then(([kpis, trends]) => {
        setKpiData(kpis);
        setTrendData(trends);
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
    const empty = { start_date: '', end_date: '', category: '', product: '' };
    setFilters(empty);
    if (selectedId) loadAnalytics(selectedId, empty);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Business Analytics</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Interactive revenue, product, category, and monthly performance analysis.
          </p>
        </div>
        <DatasetSelector
          datasets={datasets}
          selectedId={selectedId}
          onChange={setSelectedId}
        />
      </div>

      {/* Filter Bar */}
      <form
        onSubmit={handleApplyFilters}
        className="grid grid-cols-1 gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs dark:border-slate-800 dark:bg-slate-900 sm:grid-cols-2 lg:grid-cols-5"
      >
        <div>
          <label className="block text-xs font-medium text-slate-500">Start Date</label>
          <input
            type="date"
            value={filters.start_date}
            onChange={(e) => setFilters({ ...filters, start_date: e.target.value })}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-500">End Date</label>
          <input
            type="date"
            value={filters.end_date}
            onChange={(e) => setFilters({ ...filters, end_date: e.target.value })}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-500">Category</label>
          <input
            type="text"
            placeholder="e.g. Electronics"
            value={filters.category}
            onChange={(e) => setFilters({ ...filters, category: e.target.value })}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
        </div>
        <div>
          <label className="block text-xs font-medium text-slate-500">Product</label>
          <input
            type="text"
            placeholder="e.g. Laptop"
            value={filters.product}
            onChange={(e) => setFilters({ ...filters, product: e.target.value })}
            className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
        </div>
        <div className="flex items-end gap-2">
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

      {!loading && kpiData && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold">Monthly Revenue Comparison</h2>
              {trendData && (
                <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                  Trend: {trendData.trend_direction}
                </span>
              )}
            </div>
            {kpiData.monthly_performance.length > 0 ? (
              <PlotlyChart
                data={[
                  {
                    x: kpiData.monthly_performance.map((m) => m.period),
                    y: kpiData.monthly_performance.map((m) => m.revenue),
                    type: 'bar',
                    marker: { color: '#4f46e5' },
                    name: 'Revenue',
                  },
                ]}
              />
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">
                No monthly data available for the active filter selection.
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
              <p className="py-12 text-center text-sm text-slate-500">
                Category column not present in dataset.
              </p>
            )}
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900 lg:col-span-2">
            <h2 className="text-base font-semibold">Product Performance</h2>
            {kpiData.product_performance.length > 0 ? (
              <PlotlyChart
                className="h-80 w-full"
                data={[
                  {
                    x: kpiData.product_performance.map((p) => p.product),
                    y: kpiData.product_performance.map((p) => p.revenue),
                    type: 'bar',
                    marker: { color: '#10b981' },
                  },
                ]}
              />
            ) : (
              <p className="py-12 text-center text-sm text-slate-500">
                Product performance unavailable for the active filter selection.
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}

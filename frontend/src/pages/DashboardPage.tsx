import { useEffect, useState } from 'react';
import {
  DollarSign,
  Package,
  ShoppingCart,
  TrendingUp,
  Users,
  Wallet,
} from 'lucide-react';
import { Link } from 'react-router-dom';
import { DatasetSelector } from '../components/DatasetSelector';
import { KPICard } from '../components/KPICard';
import { PlotlyChart } from '../components/PlotlyChart';
import {
  fetchDatasetKPIs,
  fetchDatasets,
  fetchDatasetTrends,
} from '../services/api';
import type { Dataset, DatasetKPIResponse, TrendResponse } from '../types/api';

function formatCurrency(val: number | null | undefined) {
  if (val === null || val === undefined) return null;
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 2,
  }).format(val);
}

export function DashboardPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [kpiData, setKpiData] = useState<DatasetKPIResponse | null>(null);
  const [trendData, setTrendData] = useState<TrendResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDatasets()
      .then((res) => {
        setDatasets(res.results);
        if (res.results.length > 0) {
          setSelectedId(res.results[0].id);
        } else {
          setLoading(false);
        }
      })
      .catch(() => {
        setError('Unable to load datasets.');
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    setError(null);
    Promise.all([fetchDatasetKPIs(selectedId), fetchDatasetTrends(selectedId)])
      .then(([kpis, trends]) => {
        setKpiData(kpis);
        setTrendData(trends);
      })
      .catch(() => setError('Failed to compute KPIs for the selected dataset.'))
      .finally(() => setLoading(false));
  }, [selectedId]);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Executive BI Dashboard</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Real-time KPIs and performance overview computed from authorized datasets.
          </p>
        </div>
        <DatasetSelector
          datasets={datasets}
          selectedId={selectedId}
          onChange={setSelectedId}
        />
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">
          {error}
        </div>
      )}

      {!loading && datasets.length === 0 && (
        <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center dark:border-slate-700 dark:bg-slate-900">
          <h2 className="text-lg font-semibold">No Datasets Available</h2>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Upload a CSV or Excel business dataset in Data Management to populate your BI dashboard.
          </p>
          <Link
            to="/data-management"
            className="mt-4 inline-block rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
          >
            Go to Data Management
          </Link>
        </div>
      )}

      {loading && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <div
              key={idx}
              className="h-32 animate-pulse rounded-xl border border-slate-200 bg-slate-100 dark:border-slate-800 dark:bg-slate-900"
            />
          ))}
        </div>
      )}

      {!loading && kpiData && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-3">
            <KPICard
              title="Total Revenue"
              value={formatCurrency(kpiData.kpis.total_revenue)}
              growthPct={trendData?.growth_rate_pct}
              icon={DollarSign}
              unavailable={kpiData.unavailable_kpis.includes('total_revenue')}
            />
            <KPICard
              title="Total Sales (Units)"
              value={kpiData.kpis.total_sales?.toLocaleString() ?? null}
              icon={Package}
              unavailable={kpiData.unavailable_kpis.includes('total_sales')}
            />
            <KPICard
              title="Total Orders"
              value={kpiData.kpis.total_orders.toLocaleString()}
              icon={ShoppingCart}
            />
            <KPICard
              title="Average Order Value"
              value={formatCurrency(kpiData.kpis.average_order_value)}
              icon={TrendingUp}
            />
            <KPICard
              title="Total Customers"
              value={kpiData.kpis.customer_count?.toLocaleString() ?? null}
              icon={Users}
              unavailable={kpiData.unavailable_kpis.includes('customer_count')}
            />
            <KPICard
              title="Profit"
              value={formatCurrency(kpiData.kpis.profit)}
              subtitle={
                kpiData.kpis.profit_margin !== null
                  ? `Margin: ${kpiData.kpis.profit_margin}%`
                  : undefined
              }
              icon={Wallet}
              unavailable={kpiData.unavailable_kpis.includes('profit')}
            />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
              <h2 className="text-base font-semibold">Monthly Revenue Trend</h2>
              {kpiData.monthly_performance.length > 0 ? (
                <PlotlyChart
                  data={[
                    {
                      x: kpiData.monthly_performance.map((m) => m.period),
                      y: kpiData.monthly_performance.map((m) => m.revenue),
                      type: 'scatter',
                      mode: 'lines+markers',
                      line: { color: '#4f46e5', width: 3 },
                      marker: { size: 7 },
                      fill: 'tozeroy',
                      fillcolor: 'rgba(79, 70, 229, 0.08)',
                    },
                  ]}
                />
              ) : (
                <p className="py-12 text-center text-sm text-slate-500">
                  Date or revenue column unavailable for time-series chart.
                </p>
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
                <p className="py-12 text-center text-sm text-slate-500">
                  Product or revenue column unavailable.
                </p>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}

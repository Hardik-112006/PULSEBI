import { useEffect, useState } from 'react';
import { Play } from 'lucide-react';
import { DatasetSelector } from '../components/DatasetSelector';
import { PlotlyChart } from '../components/PlotlyChart';
import {
  fetchDatasetKPIs,
  fetchDatasetPredictions,
  fetchDatasets,
  runDatasetForecast,
} from '../services/api';
import type { AIAnalyticsRun, Dataset, DatasetKPIResponse } from '../types/api';

export function ForecastingPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [targetMetric, setTargetMetric] = useState<'revenue' | 'sales'>('revenue');
  const [freq, setFreq] = useState<'D' | 'W' | 'M'>('D');
  const [horizon, setHorizon] = useState<number>(14);
  const [kpiData, setKpiData] = useState<DatasetKPIResponse | null>(null);
  const [predictions, setPredictions] = useState<AIAnalyticsRun[]>([]);
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchDatasets().then((res) => {
      setDatasets(res.results);
      if (res.results.length > 0) setSelectedId(res.results[0].id);
    });
  }, []);

  const loadData = (datasetId: number) => {
    Promise.all([
      fetchDatasetKPIs(datasetId),
      fetchDatasetPredictions(datasetId),
    ]).then(([kpis, preds]) => {
      setKpiData(kpis);
      setPredictions(preds.predictions);
    });
  };

  useEffect(() => {
    if (selectedId) loadData(selectedId);
  }, [selectedId]);

  const handleRunForecast = async () => {
    if (!selectedId || running) return;
    setRunning(true);
    setMessage(null);
    setError(null);
    try {
      await runDatasetForecast(selectedId, {
        target_metric: targetMetric,
        freq,
        horizon,
      });
      loadData(selectedId);
      setMessage(`Updated ${targetMetric} forecast (${freq}, ${horizon} periods).`);
    } catch {
      setError('Forecasting requires at least 6 dated periods for the selected metric and frequency.');
    } finally {
      setRunning(false);
    }
  };

  const latestForecast = predictions[0];
  const historicalSeries = Array.isArray(latestForecast?.results?.historical)
    ? (latestForecast.results.historical as Array<{ period: string; value: number }>)
    : kpiData?.monthly_performance.map((m) => ({ period: m.period, value: m.revenue })) ?? [];
  const forecastSeries = Array.isArray(latestForecast?.results?.forecast)
    ? (latestForecast.results.forecast as Array<{
        period: string;
        value: number;
        lower_bound?: number;
        upper_bound?: number;
      }>)
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Sales & Revenue Forecasting</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Historical actuals compared against validated ML forecast models.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Target metric"
            value={targetMetric}
            onChange={(e) => setTargetMetric(e.target.value as 'revenue' | 'sales')}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="revenue">Revenue</option>
            <option value="sales">Sales (Units)</option>
          </select>
          <select
            aria-label="Frequency"
            value={freq}
            onChange={(e) => setFreq(e.target.value as 'D' | 'W' | 'M')}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value="D">Daily</option>
            <option value="W">Weekly</option>
            <option value="M">Monthly</option>
          </select>
          <select
            aria-label="Prediction horizon"
            value={horizon}
            onChange={(e) => setHorizon(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value={7}>7 Periods</option>
            <option value={14}>14 Periods</option>
            <option value={30}>30 Periods</option>
          </select>
          <DatasetSelector
            datasets={datasets}
            selectedId={selectedId}
            onChange={setSelectedId}
          />
          <button
            type="button"
            disabled={!selectedId || running}
            onClick={handleRunForecast}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Play className="h-4 w-4" />
            {running ? 'Training...' : 'Run Forecast'}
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
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">
          {error}
        </div>
      )}

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-semibold">Historical Actuals vs. Predicted Values</h2>
        {historicalSeries.length > 0 ? (
          <PlotlyChart
            className="h-80 w-full"
            data={[
              {
                x: historicalSeries.map((m) => m.period),
                y: historicalSeries.map((m) => m.value),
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
                      name: 'ML Forecast (Predicted)',
                      line: { color: '#f59e0b', width: 3, dash: 'dash' },
                    },
                    {
                      x: forecastSeries.map((f) => f.period),
                      y: forecastSeries.map((f) => f.upper_bound ?? f.value),
                      type: 'scatter',
                      mode: 'lines',
                      name: 'Upper 95% Bound',
                      line: { color: 'rgba(245, 158, 11, 0.25)', width: 1 },
                    },
                  ]
                : []),
            ]}
          />
        ) : (
          <p className="py-12 text-center text-sm text-slate-500">
            Select a dataset with date and revenue columns to view historical series.
          </p>
        )}
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-semibold">Model Performance Metrics</h2>
        {latestForecast ? (
          <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
              <p className="text-xs text-slate-500">Selected Model</p>
              <p className="mt-1 font-semibold">{latestForecast.model_name}</p>
            </div>
            {Object.entries(latestForecast.metrics || {}).map(([metric, val]) => (
              <div key={metric} className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                <p className="text-xs text-slate-500">{metric}</p>
                <p className="mt-1 font-semibold">{val ?? 'N/A'}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="mt-2 text-sm text-slate-500">
            Click <strong>Run Forecast</strong> above to train and evaluate candidate models on this dataset.
          </p>
        )}
      </div>
    </div>
  );
}

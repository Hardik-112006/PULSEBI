import { useEffect, useState } from 'react';
import { DatasetSelector } from '../components/DatasetSelector';
import { PlotlyChart } from '../components/PlotlyChart';
import {
  fetchDatasetKPIs,
  fetchDatasetPredictions,
  fetchDatasets,
} from '../services/api';
import type { AIAnalyticsRun, Dataset, DatasetKPIResponse } from '../types/api';

export function ForecastingPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [horizon, setHorizon] = useState<number>(30);
  const [kpiData, setKpiData] = useState<DatasetKPIResponse | null>(null);
  const [predictions, setPredictions] = useState<AIAnalyticsRun[]>([]);

  useEffect(() => {
    fetchDatasets().then((res) => {
      setDatasets(res.results);
      if (res.results.length > 0) setSelectedId(res.results[0].id);
    });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    Promise.all([
      fetchDatasetKPIs(selectedId),
      fetchDatasetPredictions(selectedId),
    ]).then(([kpis, preds]) => {
      setKpiData(kpis);
      setPredictions(preds.predictions);
    });
  }, [selectedId]);

  const latestForecast = predictions[0];
  const forecastSeries = Array.isArray(latestForecast?.results?.forecast)
    ? (latestForecast.results.forecast as Array<{ period: string; value: number }>)
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Sales & Revenue Forecasting</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Historical actuals compared against executed ML forecast models.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <select
            aria-label="Prediction horizon"
            value={horizon}
            onChange={(e) => setHorizon(Number(e.target.value))}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-900"
          >
            <option value={30}>30 Days</option>
            <option value={60}>60 Days</option>
            <option value={90}>90 Days</option>
          </select>
          <DatasetSelector
            datasets={datasets}
            selectedId={selectedId}
            onChange={setSelectedId}
          />
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-semibold">Historical Actuals vs. Predicted Values</h2>
        {kpiData && kpiData.monthly_performance.length > 0 ? (
          <PlotlyChart
            className="h-80 w-full"
            data={[
              {
                x: kpiData.monthly_performance.map((m) => m.period),
                y: kpiData.monthly_performance.map((m) => m.revenue),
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
              <p className="text-xs text-slate-500">Model</p>
              <p className="mt-1 font-semibold">{latestForecast.model_name}</p>
            </div>
            {Object.entries(latestForecast.metrics || {}).map(([metric, val]) => (
              <div key={metric} className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800">
                <p className="text-xs text-slate-500">{metric}</p>
                <p className="mt-1 font-semibold">{val}</p>
              </div>
            ))}
          </div>
        ) : (
          <p className="mt-2 text-sm text-amber-600 dark:text-amber-400">
            No forecast run executed yet for this dataset ({horizon}-day horizon). Live ML training
            endpoint (<code className="text-xs">POST /api/ml/forecast/</code>) will be connected in
            Phase 6.
          </p>
        )}
      </div>
    </div>
  );
}

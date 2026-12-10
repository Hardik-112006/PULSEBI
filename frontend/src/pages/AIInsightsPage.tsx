import { useEffect, useState } from 'react';
import { Sparkles } from 'lucide-react';
import { DatasetSelector } from '../components/DatasetSelector';
import {
  fetchDatasetAnomalies,
  fetchDatasetPredictions,
  fetchDatasets,
  fetchDatasetTrends,
  fetchRecommendations,
  runDatasetAnomalies,
  runDatasetRecommendations,
  runDatasetRootCause,
  updateRecommendationStatus,
} from '../services/api';
import type {
  AIAnalyticsRun,
  AIRecommendation,
  Dataset,
  TrendResponse,
} from '../types/api';

export function AIInsightsPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [trend, setTrend] = useState<TrendResponse | null>(null);
  const [anomalies, setAnomalies] = useState<AIAnalyticsRun[]>([]);
  const [predictions, setPredictions] = useState<AIAnalyticsRun[]>([]);
  const [recommendations, setRecommendations] = useState<AIRecommendation[]>([]);
  const [running, setRunning] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadInsights = async (datasetId: number) => {
    const [tr, anom, pred, recs] = await Promise.all([
      fetchDatasetTrends(datasetId),
      fetchDatasetAnomalies(datasetId),
      fetchDatasetPredictions(datasetId),
      fetchRecommendations(1, datasetId),
    ]);
    setTrend(tr);
    setAnomalies(anom.results);
    setPredictions(pred.predictions);
    setRecommendations(recs.results);
  };

  useEffect(() => {
    fetchDatasets()
      .then((res) => {
        setDatasets(res.results);
        if (res.results.length > 0) setSelectedId(res.results[0].id);
      })
      .catch(() => setError('Unable to load datasets.'));
  }, []);

  useEffect(() => {
    if (selectedId) {
      setMessage(null);
      setError(null);
      loadInsights(selectedId).catch(() => setError('Failed to load AI insights.'));
    }
  }, [selectedId]);

  const handleRunInsights = async () => {
    if (!selectedId || running) return;
    setRunning(true);
    setMessage(null);
    setError(null);
    try {
      await Promise.all([
        runDatasetAnomalies(selectedId),
        runDatasetRootCause(selectedId),
        runDatasetRecommendations(selectedId),
      ]);
      await loadInsights(selectedId);
      setMessage('AI analysis completed and updated with the latest dataset results.');
    } catch {
      setError('Failed to run AI analysis. Verify the dataset has valid dated records.');
    } finally {
      setRunning(false);
    }
  };

  const handleStatusChange = async (
    id: number,
    status: AIRecommendation['status']
  ) => {
    const updated = await updateRecommendationStatus(id, status);
    setRecommendations((prev) => prev.map((r) => (r.id === id ? updated : r)));
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">AI Insights & Recommendations</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Trend diagnostics, anomaly detections, root cause attribution, and business actions.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <DatasetSelector
            datasets={datasets}
            selectedId={selectedId}
            onChange={setSelectedId}
          />
          <button
            type="button"
            disabled={!selectedId || running}
            onClick={handleRunInsights}
            className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:opacity-60"
          >
            <Sparkles className="h-4 w-4" />
            {running ? 'Analyzing...' : 'Run AI Analysis'}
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

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-xs font-semibold uppercase text-slate-500">Trend Direction</p>
          <p className="mt-2 text-xl font-bold capitalize">
            {trend?.trend_direction.replace('_', ' ') ?? '—'}
          </p>
          <p className="mt-1 text-xs text-slate-500">
            Growth: {trend?.growth_rate_pct !== null && trend?.growth_rate_pct !== undefined ? `${trend.growth_rate_pct}%` : 'N/A'}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-xs font-semibold uppercase text-slate-500">Anomaly Scans</p>
          <p className="mt-2 text-xl font-bold">{anomalies.length}</p>
          <p className="mt-1 text-xs text-slate-500">
            Latest anomalies detected: {(anomalies[0]?.results?.anomaly_count as number) ?? 0}
          </p>
        </div>

        <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-xs font-semibold uppercase text-slate-500">Forecast Models</p>
          <p className="mt-2 text-xl font-bold">{predictions.length}</p>
          <p className="mt-1 text-xs text-slate-500">Active forecast configurations</p>
        </div>
      </div>

      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900">
        <h2 className="text-base font-semibold">AI Business Recommendations</h2>
        <div className="mt-4 space-y-3">
          {recommendations.map((rec) => (
            <div
              key={rec.id}
              className="flex flex-wrap items-start justify-between gap-4 rounded-lg border border-slate-200 p-4 dark:border-slate-800"
            >
              <div className="max-w-2xl">
                <div className="flex items-center gap-2">
                  <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300">
                    {rec.priority}
                  </span>
                  <h3 className="text-sm font-semibold">{rec.title}</h3>
                </div>
                <p className="mt-1.5 text-sm text-slate-600 dark:text-slate-400">
                  {rec.recommendation_text}
                </p>
              </div>
              <select
                value={rec.status}
                onChange={(e) =>
                  handleStatusChange(rec.id, e.target.value as AIRecommendation['status'])
                }
                className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-800"
              >
                <option value="NEW">New</option>
                <option value="REVIEWED">Reviewed</option>
                <option value="IN_PROGRESS">In Progress</option>
                <option value="IMPLEMENTED">Implemented</option>
                <option value="DISMISSED">Dismissed</option>
              </select>
            </div>
          ))}
          {recommendations.length === 0 && (
            <p className="py-6 text-center text-sm text-slate-500">
              Click <strong>Run AI Analysis</strong> above to generate evidence-backed recommendations.
            </p>
          )}
        </div>
      </div>
    </div>
  );
}

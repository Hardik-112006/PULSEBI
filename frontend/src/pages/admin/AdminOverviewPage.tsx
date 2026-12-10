import { useEffect, useState } from 'react';
import { Activity, Cpu, Database, Server, Users } from 'lucide-react';
import { fetchAdminMonitoring } from '../../services/api';
import type { AdminMonitoringData } from '../../types/api';

export function AdminOverviewPage() {
  const [data, setData] = useState<AdminMonitoringData | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetchAdminMonitoring()
      .then(setData)
      .catch(() => setError('Unable to load system monitoring metrics.'));
  }, []);

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300">
        {error}
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Admin Overview & System Monitoring</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Platform-wide visibility across user accounts, data sources, ETL pipelines, and AI/ML executions.
        </p>
      </div>

      {!data ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <div key={i} className="h-28 animate-pulse rounded-xl bg-slate-200 dark:bg-slate-800" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase text-slate-500">Users</span>
                <Users className="h-4 w-4 text-indigo-600" />
              </div>
              <p className="mt-2 text-2xl font-bold">{data.users.total}</p>
              <p className="mt-1 text-xs text-slate-500">{data.users.active} active accounts</p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase text-slate-500">Datasets</span>
                <Database className="h-4 w-4 text-emerald-600" />
              </div>
              <p className="mt-2 text-2xl font-bold">{data.datasets.total}</p>
              <p className="mt-1 text-xs text-slate-500">
                {data.datasets.completed} completed • {data.datasets.failed} failed
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase text-slate-500">ETL Runs</span>
                <Activity className="h-4 w-4 text-amber-600" />
              </div>
              <p className="mt-2 text-2xl font-bold">{data.etl_runs.total}</p>
              <p className="mt-1 text-xs text-slate-500">
                {data.etl_runs.success} success • {data.etl_runs.failed} failed
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold uppercase text-slate-500">AI / ML Runs</span>
                <Cpu className="h-4 w-4 text-purple-600" />
              </div>
              <p className="mt-2 text-2xl font-bold">{data.ml_runs.total}</p>
              <p className="mt-1 text-xs text-slate-500">
                {data.data_sources.active}/{data.data_sources.total} data sources active
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center gap-2">
                <Server className="h-4 w-4 text-indigo-600" />
                <h2 className="text-base font-semibold">Recent ETL Pipeline Executions</h2>
              </div>
              <div className="mt-4 space-y-2">
                {data.etl_runs.recent.map((run) => (
                  <div
                    key={run.id}
                    className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs dark:border-slate-800 dark:bg-slate-800/50"
                  >
                    <span className="font-semibold">{run.dataset__name}</span>
                    <span>
                      {run.status} • {run.rows_processed} rows
                    </span>
                  </div>
                ))}
                {data.etl_runs.recent.length === 0 && (
                  <p className="py-4 text-center text-xs text-slate-500">No ETL runs recorded yet.</p>
                )}
              </div>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center gap-2">
                <Cpu className="h-4 w-4 text-purple-600" />
                <h2 className="text-base font-semibold">Recent AI/ML Model Executions</h2>
              </div>
              <div className="mt-4 space-y-2">
                {data.ml_runs.recent.map((ml) => (
                  <div
                    key={ml.id}
                    className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs dark:border-slate-800 dark:bg-slate-800/50"
                  >
                    <span className="font-semibold">
                      {ml.analysis_type} ({ml.dataset__name})
                    </span>
                    <span className="text-slate-500">{ml.model_name}</span>
                  </div>
                ))}
                {data.ml_runs.recent.length === 0 && (
                  <p className="py-4 text-center text-xs text-slate-500">No ML runs recorded yet.</p>
                )}
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

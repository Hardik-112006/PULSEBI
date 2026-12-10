import { useEffect, useState } from 'react';
import { CheckCheck } from 'lucide-react';
import {
  fetchAlerts,
  markAlertRead,
  markAllAlertsRead,
} from '../services/api';
import type { AlertItem } from '../types/api';

export function AlertsPage() {
  const [alerts, setAlerts] = useState<AlertItem[]>([]);

  const loadAlerts = async () => {
    const res = await fetchAlerts();
    setAlerts(res.results);
  };

  useEffect(() => {
    loadAlerts();
  }, []);

  const handleMarkRead = async (id: number) => {
    const updated = await markAlertRead(id);
    setAlerts((prev) => prev.map((a) => (a.id === id ? updated : a)));
  };

  const handleMarkAll = async () => {
    await markAllAlertsRead();
    await loadAlerts();
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Alerts & Notifications</h1>
          <p className="text-sm text-slate-500 dark:text-slate-400">
            Business anomalies, KPI threshold alerts, and ETL status notifications.
          </p>
        </div>
        <button
          type="button"
          onClick={handleMarkAll}
          className="inline-flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 py-2 text-xs font-semibold hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-900 dark:hover:bg-slate-800"
        >
          <CheckCheck className="h-4 w-4" /> Mark All Read
        </button>
      </div>

      <div className="space-y-3">
        {alerts.map((alert) => (
          <div
            key={alert.id}
            className={`flex flex-wrap items-center justify-between gap-4 rounded-xl border p-4 ${
              alert.is_read
                ? 'border-slate-200 bg-white opacity-75 dark:border-slate-800 dark:bg-slate-900'
                : 'border-indigo-200 bg-indigo-50/40 dark:border-indigo-900/60 dark:bg-indigo-950/20'
            }`}
          >
            <div>
              <div className="flex items-center gap-2">
                <span className="rounded-full bg-amber-100 px-2.5 py-0.5 text-[11px] font-semibold text-amber-800 dark:bg-amber-950/60 dark:text-amber-300">
                  {alert.severity}
                </span>
                <span className="text-xs font-semibold text-slate-500">
                  {alert.alert_type}
                </span>
              </div>
              <p className="mt-1.5 text-sm font-medium">{alert.message}</p>
            </div>
            {!alert.is_read && (
              <button
                type="button"
                onClick={() => handleMarkRead(alert.id)}
                className="rounded-lg bg-indigo-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-indigo-700"
              >
                Mark Read
              </button>
            )}
          </div>
        ))}
        {alerts.length === 0 && (
          <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500 dark:border-slate-800 dark:bg-slate-900">
            No alerts or notifications.
          </div>
        )}
      </div>
    </div>
  );
}

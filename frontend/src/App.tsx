import { useEffect, useState } from 'react';
import { BrowserRouter, Link, Route, Routes } from 'react-router-dom';
import { fetchHealthStatus, type HealthResponse } from './services/api';

function SystemOverview() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  useEffect(() => {
    let active = true;

    fetchHealthStatus()
      .then((data) => {
        if (active) {
          setHealth(data);
          setError(null);
        }
      })
      .catch(() => {
        if (active) {
          setError('Unable to reach backend API (/api/health/).');
        }
      })
      .finally(() => {
        if (active) {
          setLoading(false);
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-indigo-600">
              Phase 1 — Project Foundation
            </p>
            <h2 className="mt-1 text-2xl font-bold text-slate-900">
              AI-Driven Business Intelligence Dashboard
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Platform shell initialized. Core modules will be enabled across Phases 2–7.
            </p>
          </div>
          <span
            className={`inline-flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${
              loading
                ? 'bg-slate-100 text-slate-600'
                : health?.status === 'ok'
                  ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
                  : 'bg-rose-50 text-rose-700 ring-1 ring-rose-200'
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                loading
                  ? 'bg-slate-400'
                  : health?.status === 'ok'
                    ? 'bg-emerald-500'
                    : 'bg-rose-500'
              }`}
            />
            {loading
              ? 'Checking API...'
              : health?.status === 'ok'
                ? 'Backend Connected'
                : 'Backend Offline'}
          </span>
        </div>

        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-4">
            <p className="text-xs font-medium text-slate-500">API Status</p>
            <p className="mt-1 text-lg font-semibold text-slate-900">
              {loading ? 'Loading...' : error ? 'Unavailable' : health?.status.toUpperCase()}
            </p>
          </div>
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-4">
            <p className="text-xs font-medium text-slate-500">Database</p>
            <p className="mt-1 text-lg font-semibold text-slate-900">
              {loading ? 'Loading...' : error ? 'Unknown' : health?.database}
            </p>
          </div>
          <div className="rounded-lg border border-slate-100 bg-slate-50 p-4">
            <p className="text-xs font-medium text-slate-500">API Version</p>
            <p className="mt-1 text-lg font-semibold text-slate-900">
              {loading ? 'Loading...' : error ? '—' : health?.version}
            </p>
          </div>
        </div>

        {error && (
          <p className="mt-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-sm text-rose-700">
            {error}
          </p>
        )}
      </div>
    </div>
  );
}

export function App() {
  return (
    <BrowserRouter>
      <div className="flex min-h-screen bg-slate-50 text-slate-900">
        <aside className="hidden w-64 flex-col border-r border-slate-200 bg-white p-5 md:flex">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white">
              BI
            </div>
            <div>
              <p className="text-sm font-bold text-slate-900">AI BI Platform</p>
              <p className="text-xs text-slate-500">Enterprise Analytics</p>
            </div>
          </div>

          <nav className="mt-8 space-y-1">
            <Link
              to="/"
              className="block rounded-lg bg-indigo-50 px-3 py-2 text-sm font-medium text-indigo-700"
            >
              System Foundation
            </Link>
          </nav>
        </aside>

        <div className="flex flex-1 flex-col">
          <header className="flex h-16 items-center justify-between border-b border-slate-200 bg-white px-6">
            <h1 className="text-sm font-semibold text-slate-700">
              Workspace Overview
            </h1>
            <span className="text-xs text-slate-500">v0.1.0</span>
          </header>

          <main className="flex-1 p-6">
            <Routes>
              <Route path="/" element={<SystemOverview />} />
            </Routes>
          </main>
        </div>
      </div>
    </BrowserRouter>
  );
}

export default App;

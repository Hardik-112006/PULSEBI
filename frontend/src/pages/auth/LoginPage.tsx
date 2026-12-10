import { useState, type FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { PasswordInput } from '../../components/PasswordInput';
import { useAuth } from '../../context/AuthContext';

export function LoginPage() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [keepLoggedIn, setKeepLoggedIn] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      await login(username, password);
      if (!keepLoggedIn) {
        sessionStorage.setItem('bi_session_only', 'true');
      } else {
        sessionStorage.removeItem('bi_session_only');
      }
      navigate('/');
    } catch {
      setError('Invalid username or password.');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-blue-600 via-indigo-600 to-purple-700 p-4 sm:p-6">
      <div className="grid w-full max-w-5xl grid-cols-1 overflow-hidden rounded-2xl bg-white shadow-2xl dark:bg-slate-900 md:grid-cols-2">
        {/* Left Section: Login Form */}
        <div className="flex flex-col justify-center p-8 sm:p-10 lg:p-12">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white shadow-xs">
              BI
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900 dark:text-slate-100">
              PowerBI
            </span>
          </div>

          <h1 className="mt-6 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            Welcome Back
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">
            Sign in to access your AI-Driven Business Intelligence workspace.
          </p>

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
                Username
              </label>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
                placeholder="analyst_user"
              />
            </div>

            <div>
              <label className="block text-xs font-semibold uppercase tracking-wide text-slate-600 dark:text-slate-300">
                Password
              </label>
              <PasswordInput
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3.5 py-2.5 text-sm text-slate-900 focus:border-indigo-500 focus:outline-none dark:border-slate-700 dark:bg-slate-800 dark:text-slate-100"
                placeholder="••••••••"
              />
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="flex cursor-pointer items-center gap-2 text-slate-600 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={keepLoggedIn}
                  onChange={(e) => setKeepLoggedIn(e.target.checked)}
                  className="h-4 w-4 rounded border-slate-300 text-indigo-600 focus:ring-indigo-500"
                />
                Keep me logged in
              </label>
              <Link
                to="/forgot-password"
                className="font-medium text-indigo-600 hover:underline dark:text-indigo-400"
              >
                Forgot password?
              </Link>
            </div>

            {error && (
              <p className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700 dark:border-rose-900 dark:bg-rose-950/50 dark:text-rose-300">
                {error}
              </p>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-sm font-semibold text-white transition-colors hover:bg-indigo-700 disabled:opacity-60"
            >
              {submitting ? 'Signing in...' : 'Sign In'}
            </button>
          </form>

          <p className="mt-6 text-center text-xs text-slate-500 dark:text-slate-400">
            Don&apos;t have an account?{' '}
            <Link to="/register" className="font-semibold text-indigo-600 hover:underline dark:text-indigo-400">
              Sign Up
            </Link>
          </p>
        </div>

        {/* Right Section: Welcome & Analytics Illustration Panel */}
        <div className="hidden flex-col justify-between bg-indigo-50/90 p-8 dark:bg-slate-800/80 md:flex lg:p-10">
          <div className="flex justify-end">
            <span className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-xs font-semibold text-indigo-700 shadow-xs dark:bg-slate-900 dark:text-indigo-300">
              <span className="h-2 w-2 rounded-full bg-indigo-600" />
              PowerBI Analytics
            </span>
          </div>

          <div className="my-6 flex items-center justify-center">
            <svg
              viewBox="0 0 360 260"
              className="w-full max-w-xs"
              fill="none"
              xmlns="http://www.w3.org/2000/svg"
              aria-label="Business intelligence analytics illustration"
            >
              {/* Background Analytics Card */}
              <rect x="30" y="24" width="300" height="176" rx="16" fill="#FFFFFF" stroke="#E2E8F0" strokeWidth="2" />
              {/* Top Window Dots */}
              <circle cx="52" cy="42" r="4" fill="#CBD5E1" />
              <circle cx="66" cy="42" r="4" fill="#CBD5E1" />
              <circle cx="80" cy="42" r="4" fill="#CBD5E1" />
              {/* Bar Chart */}
              <rect x="54" y="128" width="20" height="44" rx="4" fill="#C7D2FE" />
              <rect x="84" y="106" width="20" height="66" rx="4" fill="#818CF8" />
              <rect x="114" y="88" width="20" height="84" rx="4" fill="#4F46E5" />
              <rect x="144" y="114" width="20" height="58" rx="4" fill="#6366F1" />
              {/* Trend Line Card */}
              <rect x="184" y="68" width="124" height="62" rx="10" fill="#F8FAFC" stroke="#E2E8F0" strokeWidth="1.5" />
              <path
                d="M198 112L222 96L248 104L276 82L294 88"
                stroke="#4F46E5"
                strokeWidth="3"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <circle cx="276" cy="82" r="4" fill="#10B981" />
              {/* KPI Pill */}
              <rect x="184" y="142" width="124" height="34" rx="8" fill="#EEF2FF" />
              <rect x="196" y="153" width="54" height="12" rx="4" fill="#4F46E5" opacity="0.8" />
              <rect x="260" y="153" width="36" height="12" rx="4" fill="#10B981" />
              {/* Desk & Person Silhouette */}
              <rect x="20" y="212" width="320" height="8" rx="4" fill="#CBD5E1" />
              <circle cx="180" cy="182" r="14" fill="#4338CA" />
              <path d="M154 212C154 198.745 165.641 190 180 190C194.359 190 206 198.745 206 212H154Z" fill="#4F46E5" />
            </svg>
          </div>

          <div className="text-center">
            <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">
              Intelligent Decisions, Powered by Data
            </h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
              Transform raw business datasets into interactive KPIs, validated ML forecasts,
              anomaly alerts, and actionable recommendations.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

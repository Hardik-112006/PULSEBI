import type { LucideIcon } from 'lucide-react';

interface KPICardProps {
  title: string;
  value: string | number | null | undefined;
  subtitle?: string;
  growthPct?: number | null;
  icon: LucideIcon;
  unavailable?: boolean;
}

export function KPICard({
  title,
  value,
  subtitle,
  growthPct,
  icon: Icon,
  unavailable,
}: KPICardProps) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs transition-shadow hover:shadow-md dark:border-slate-800 dark:bg-slate-900">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-slate-500 dark:text-slate-400">
            {title}
          </p>
          <p className="mt-2 text-2xl font-bold tracking-tight">
            {unavailable || value === null || value === undefined ? 'N/A' : value}
          </p>
        </div>
        <div className="rounded-lg bg-indigo-50 p-2.5 text-indigo-600 dark:bg-indigo-950/60 dark:text-indigo-400">
          <Icon className="h-5 w-5" />
        </div>
      </div>

      <div className="mt-3 flex items-center justify-between text-xs">
        {unavailable || value === null || value === undefined ? (
          <span className="text-amber-600 dark:text-amber-400">
            Column not present in dataset
          </span>
        ) : (
          <span className="text-slate-500 dark:text-slate-400">{subtitle || 'Live dataset metric'}</span>
        )}

        {growthPct !== null && growthPct !== undefined && (
          <span
            className={`rounded-full px-2 py-0.5 font-semibold ${
              growthPct >= 0
                ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                : 'bg-rose-50 text-rose-700 dark:bg-rose-950/60 dark:text-rose-300'
            }`}
          >
            {growthPct >= 0 ? `+${growthPct}%` : `${growthPct}%`}
          </span>
        )}
      </div>
    </div>
  );
}

import type { ReactNode } from 'react';

interface AuthSplitLayoutProps {
  heading: string;
  subheading: string;
  children: ReactNode;
}

export function AuthSplitLayout({ heading, subheading, children }: AuthSplitLayoutProps) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-blue-600 via-indigo-600 to-purple-700 p-4 sm:p-6">
      <div className="grid w-full max-w-5xl grid-cols-1 overflow-hidden rounded-2xl bg-white shadow-2xl dark:bg-slate-900 md:grid-cols-2">
        {/* Left Section: Form */}
        <div className="flex flex-col justify-center p-8 sm:p-10 lg:p-12">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white shadow-xs">
              BI
            </div>
            <span className="text-lg font-bold tracking-tight text-slate-900 dark:text-slate-100">
              PulseBI
            </span>
          </div>

          <h1 className="mt-6 text-2xl font-bold tracking-tight text-slate-900 dark:text-slate-100">
            {heading}
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{subheading}</p>

          <div className="mt-6">{children}</div>
        </div>

        {/* Right Section: Welcome & Analytics Illustration Panel */}
        <div className="hidden flex-col justify-between bg-indigo-50/90 p-8 dark:bg-slate-800/80 md:flex lg:p-10">
          <div className="flex justify-end">
            <span className="inline-flex items-center gap-2 rounded-full bg-white px-3 py-1 text-xs font-semibold text-indigo-700 shadow-xs dark:bg-slate-900 dark:text-indigo-300">
              <span className="h-2 w-2 rounded-full bg-indigo-600" />
              PulseBI Analytics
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
              <rect x="30" y="24" width="300" height="176" rx="16" fill="#FFFFFF" stroke="#E2E8F0" strokeWidth="2" />
              <circle cx="52" cy="42" r="4" fill="#CBD5E1" />
              <circle cx="66" cy="42" r="4" fill="#CBD5E1" />
              <circle cx="80" cy="42" r="4" fill="#CBD5E1" />
              <rect x="54" y="128" width="20" height="44" rx="4" fill="#C7D2FE" />
              <rect x="84" y="106" width="20" height="66" rx="4" fill="#818CF8" />
              <rect x="114" y="88" width="20" height="84" rx="4" fill="#4F46E5" />
              <rect x="144" y="114" width="20" height="58" rx="4" fill="#6366F1" />
              <rect x="184" y="68" width="124" height="62" rx="10" fill="#F8FAFC" stroke="#E2E8F0" strokeWidth="1.5" />
              <path
                d="M198 112L222 96L248 104L276 82L294 88"
                stroke="#4F46E5"
                strokeWidth="3"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <circle cx="276" cy="82" r="4" fill="#10B981" />
              <rect x="184" y="142" width="124" height="34" rx="8" fill="#EEF2FF" />
              <rect x="196" y="153" width="54" height="12" rx="4" fill="#4F46E5" opacity="0.8" />
              <rect x="260" y="153" width="36" height="12" rx="4" fill="#10B981" />
              <rect x="20" y="212" width="320" height="8" rx="4" fill="#CBD5E1" />
              <circle cx="180" cy="182" r="14" fill="#4338CA" />
              <path d="M154 212C154 198.745 165.641 190 180 190C194.359 190 206 198.745 206 212H154Z" fill="#4F46E5" />
            </svg>
          </div>

          <div className="text-center">
            <h2 className="text-base font-bold text-slate-900 dark:text-slate-100">
              Intelligent Decisions, Powered by PulseBI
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

import type { ReactNode } from 'react';

interface AuthSplitLayoutProps {
  heading: string;
  subheading: string;
  children: ReactNode;
}

export function AuthSplitLayout({ heading, subheading, children }: AuthSplitLayoutProps) {
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-slate-900 via-indigo-950 to-slate-900 p-4 sm:p-6">
      <div className="grid w-full max-w-5xl grid-cols-1 overflow-hidden rounded-xl border border-slate-200/80 bg-white shadow-xl dark:border-slate-800 dark:bg-slate-900 md:grid-cols-2">
        {/* Left Section: Form */}
        <div className="flex flex-col justify-center p-8 sm:p-10 lg:p-12">
          <div className="flex items-center gap-2.5">
            <div className="flex h-8 w-8 items-center justify-center rounded-md bg-indigo-600 text-xs font-bold text-white">
              PW
            </div>
            <span className="text-base font-bold tracking-tight text-slate-900 dark:text-slate-100">
              PW Pulse BI
            </span>
          </div>

          <h1 className="mt-6 text-2xl font-semibold tracking-tight text-slate-900 dark:text-slate-100">
            {heading}
          </h1>
          <p className="mt-1 text-sm text-slate-500 dark:text-slate-400">{subheading}</p>

          <div className="mt-6">{children}</div>
        </div>

        {/* Right Section: Welcome & Analytics Panel */}
        <div className="hidden flex-col justify-between border-l border-slate-100 bg-slate-50 p-8 dark:border-slate-800 dark:bg-slate-800/60 md:flex lg:p-10">
          <div className="flex justify-end">
            <span className="inline-flex items-center gap-2 rounded-md border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200">
              <span className="h-2 w-2 rounded-full bg-indigo-600" />
              PW Pulse BI Platform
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
              <rect x="30" y="24" width="300" height="176" rx="12" fill="#FFFFFF" stroke="#E2E8F0" strokeWidth="2" />
              <circle cx="52" cy="42" r="4" fill="#CBD5E1" />
              <circle cx="66" cy="42" r="4" fill="#CBD5E1" />
              <circle cx="80" cy="42" r="4" fill="#CBD5E1" />
              <rect x="54" y="128" width="20" height="44" rx="3" fill="#C7D2FE" />
              <rect x="84" y="106" width="20" height="66" rx="3" fill="#818CF8" />
              <rect x="114" y="88" width="20" height="84" rx="3" fill="#4F46E5" />
              <rect x="144" y="114" width="20" height="58" rx="3" fill="#6366F1" />
              <rect x="184" y="68" width="124" height="62" rx="8" fill="#F8FAFC" stroke="#E2E8F0" strokeWidth="1.5" />
              <path
                d="M198 112L222 96L248 104L276 82L294 88"
                stroke="#4F46E5"
                strokeWidth="3"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
              <circle cx="276" cy="82" r="4" fill="#10B981" />
              <rect x="184" y="142" width="124" height="34" rx="6" fill="#EEF2FF" />
              <rect x="196" y="153" width="54" height="12" rx="3" fill="#4F46E5" opacity="0.85" />
              <rect x="260" y="153" width="36" height="12" rx="3" fill="#10B981" />
              <rect x="20" y="212" width="320" height="8" rx="4" fill="#CBD5E1" />
              <circle cx="180" cy="182" r="14" fill="#3730A3" />
              <path d="M154 212C154 198.745 165.641 190 180 190C194.359 190 206 198.745 206 212H154Z" fill="#4F46E5" />
            </svg>
          </div>

          <div className="text-center">
            <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
              Enterprise Business Intelligence
            </h2>
            <p className="mt-1.5 text-xs leading-relaxed text-slate-600 dark:text-slate-400">
              Monitor KPIs, track quarterly performance, forecast demand, and manage business reports in one unified workspace.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}

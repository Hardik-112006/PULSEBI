import { Link } from 'react-router-dom';

export function ForgotPasswordPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 px-4 dark:bg-slate-950">
      <div className="w-full max-w-md rounded-2xl border border-slate-200 bg-white p-8 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <h1 className="text-xl font-bold">Password Recovery</h1>
        <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
          Self-service email password reset requires an SMTP / password-reset token endpoint
          (<code className="rounded bg-slate-100 px-1 py-0.5 text-xs dark:bg-slate-800">POST /api/auth/password-reset/</code>),
          which is not yet enabled on the backend.
        </p>
        <p className="mt-3 text-sm text-slate-600 dark:text-slate-400">
          Signed-in users can update their password anytime under <strong>Settings → Security</strong>,
          or contact a platform <strong>Admin</strong> to reset account access.
        </p>
        <Link
          to="/login"
          className="mt-6 inline-block w-full rounded-lg bg-indigo-600 px-4 py-2.5 text-center text-sm font-semibold text-white hover:bg-indigo-700"
        >
          Back to Sign In
        </Link>
      </div>
    </div>
  );
}

import { useEffect, useState } from 'react';
import { ShieldCheck } from 'lucide-react';
import { fetchAdminRoles } from '../../services/api';
import type { Role } from '../../types/api';

export function RoleManagementPage() {
  const [roles, setRoles] = useState<Role[]>([]);

  useEffect(() => {
    fetchAdminRoles().then((res) => setRoles(res.results));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">Role & Permission Matrix</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Backend-enforced RBAC roles stored in PostgreSQL.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
        {roles.map((r) => (
          <div
            key={r.id}
            className="rounded-xl border border-slate-200 bg-white p-5 shadow-xs dark:border-slate-800 dark:bg-slate-900"
          >
            <div className="flex items-center gap-2.5">
              <ShieldCheck className="h-5 w-5 text-indigo-600" />
              <h2 className="text-base font-bold">{r.name}</h2>
            </div>
            <p className="mt-1 text-xs font-mono text-slate-500">{r.code}</p>
            <p className="mt-3 text-sm text-slate-600 dark:text-slate-400">{r.description}</p>
            <div className="mt-4 flex flex-wrap gap-1.5">
              {Object.entries(r.permissions || {}).map(([perm, enabled]) =>
                enabled ? (
                  <span
                    key={perm}
                    className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[11px] font-medium text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300"
                  >
                    {perm}
                  </span>
                ) : null
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

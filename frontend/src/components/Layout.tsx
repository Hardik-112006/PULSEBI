import { useEffect, useState, type ReactNode } from 'react';
import {
  Activity,
  BarChart3,
  Bell,
  Bot,
  Database,
  FileText,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  Settings,
  ShieldCheck,
  Sparkles,
  Sun,
  TrendingUp,
  Upload,
  Users,
  X,
} from 'lucide-react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { fetchUnreadAlertCount } from '../services/api';
import type { RoleCode } from '../types/api';

interface NavItem {
  to: string;
  label: string;
  icon: typeof LayoutDashboard;
}

const ROLE_NAV_MAP: Record<RoleCode, NavItem[]> = {
  ADMIN: [
    { to: '/admin', label: 'Admin Overview', icon: LayoutDashboard },
    { to: '/admin/users', label: 'User Management', icon: Users },
    { to: '/admin/roles', label: 'Role Management', icon: ShieldCheck },
    { to: '/data-management', label: 'Data Source Management', icon: Database },
    { to: '/admin/monitoring', label: 'System Monitoring', icon: Activity },
    { to: '/admin/audit-logs', label: 'Audit Logs', icon: History },
    { to: '/reports', label: 'System Reports', icon: FileText },
    { to: '/settings', label: 'Settings', icon: Settings },
  ],
  DATA_ANALYST: [
    { to: '/analyst', label: 'Analyst Overview', icon: LayoutDashboard },
    { to: '/data-management', label: 'Data Upload & ETL', icon: Upload },
    { to: '/analytics', label: 'Business Analytics', icon: BarChart3 },
    { to: '/forecasting', label: 'ML Model Evaluation', icon: TrendingUp },
    { to: '/ai-insights', label: 'AI Insights & Quality', icon: Sparkles },
    { to: '/settings', label: 'Settings', icon: Settings },
  ],
  BUSINESS_MANAGER: [
    { to: '/', label: 'Executive Overview', icon: LayoutDashboard },
    { to: '/analytics', label: 'Sales, Revenue & Trends', icon: BarChart3 },
    { to: '/forecasting', label: 'AI Predictions', icon: TrendingUp },
    { to: '/ai-insights', label: 'Anomalies & Recommendations', icon: Sparkles },
    { to: '/ai-assistant', label: 'AI Chat Assistant', icon: Bot },
    { to: '/reports', label: 'Reports', icon: FileText },
    { to: '/alerts', label: 'Alerts & Notifications', icon: Bell },
    { to: '/settings', label: 'Settings', icon: Settings },
  ],
};

export function Layout({ children }: { children: ReactNode }) {
  const { user, roleCode, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const location = useLocation();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let active = true;
    fetchUnreadAlertCount()
      .then((count) => {
        if (active) setUnreadCount(count);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const visibleNav = ROLE_NAV_MAP[roleCode || 'BUSINESS_MANAGER'] || ROLE_NAV_MAP.BUSINESS_MANAGER;
  const homePath =
    roleCode === 'ADMIN' ? '/admin' : roleCode === 'DATA_ANALYST' ? '/analyst' : '/';

  const activeBreadcrumb =
    visibleNav.find((item) => item.to === location.pathname)?.label || 'Workspace';

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  return (
    <div className="flex min-h-screen bg-slate-50 text-slate-900 dark:bg-slate-950 dark:text-slate-100">
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/50 backdrop-blur-xs lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-64 flex-col border-r border-slate-200 bg-white transition-transform duration-200 dark:border-slate-800 dark:bg-slate-900 lg:static lg:translate-x-0 ${
          sidebarOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-5 dark:border-slate-800">
          <Link to={homePath} className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-indigo-600 text-sm font-bold text-white shadow-xs">
              BI
            </div>
            <div>
              <p className="text-sm font-bold tracking-tight">PulseBI AI</p>
              <p className="text-[11px] font-medium text-indigo-600 dark:text-indigo-400">
                {user?.role?.name || 'Platform User'}
              </p>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => setSidebarOpen(false)}
            className="rounded-md p-1 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 lg:hidden"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {visibleNav.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.to === '/' || item.to === '/admin' || item.to === '/analyst'}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  `flex items-center justify-between rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                    isActive
                      ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/60 dark:text-indigo-300'
                      : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900 dark:text-slate-400 dark:hover:bg-slate-800 dark:hover:text-slate-100'
                  }`
                }
              >
                <span className="flex items-center gap-3">
                  <Icon className="h-4 w-4" />
                  {item.label}
                </span>
                {item.to === '/alerts' && unreadCount > 0 && (
                  <span className="rounded-full bg-rose-500 px-2 py-0.5 text-[10px] font-semibold text-white">
                    {unreadCount}
                  </span>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-slate-200 p-4 dark:border-slate-800">
          <div className="flex items-center justify-between">
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold">{user?.full_name || user?.username}</p>
              <p className="truncate text-xs text-slate-500 dark:text-slate-400">
                {user?.role?.name || 'Platform User'}
              </p>
            </div>
            <button
              type="button"
              onClick={handleLogout}
              title="Sign out"
              className="rounded-lg p-2 text-slate-500 transition-colors hover:bg-slate-100 hover:text-rose-600 dark:hover:bg-slate-800"
            >
              <LogOut className="h-4 w-4" />
            </button>
          </div>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between border-b border-slate-200 bg-white/90 px-4 backdrop-blur-sm dark:border-slate-800 dark:bg-slate-900/90 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setSidebarOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2 text-sm">
              <span className="text-slate-400">{user?.role?.name || 'Portal'}</span>
              <span className="text-slate-300 dark:text-slate-700">/</span>
              <span className="font-semibold text-slate-700 dark:text-slate-200">
                {activeBreadcrumb}
              </span>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="rounded-lg border border-slate-200 p-2 text-slate-600 transition-colors hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              {theme === 'dark' ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
            </button>

            <Link
              to="/alerts"
              aria-label="Notifications"
              className="relative rounded-lg border border-slate-200 p-2 text-slate-600 transition-colors hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-500 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </Link>

            <Link
              to="/settings"
              className="hidden items-center gap-2 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-200 dark:hover:bg-slate-800 sm:flex"
            >
              <span className="h-2 w-2 rounded-full bg-emerald-500" />
              {user?.username}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
}

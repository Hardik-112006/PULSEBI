import { useState, type FormEvent } from 'react';
import { LogOut } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import { PasswordInput } from '../components/PasswordInput';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import { changePasswordApi, updateProfileApi } from '../services/api';

export function SettingsPage() {
  const { user, refreshProfile, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const navigate = useNavigate();
  const [profileForm, setProfileForm] = useState({
    first_name: user?.first_name ?? '',
    last_name: user?.last_name ?? '',
    job_title: user?.job_title ?? '',
    department: user?.department ?? '',
  });
  const [pwForm, setPwForm] = useState({
    current_password: '',
    new_password: '',
    new_password_confirm: '',
  });
  const [updatingPassword, setUpdatingPassword] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const extractApiError = (err: unknown, fallback: string): string => {
    const axiosErr = err as {
      response?: { data?: { error?: string; details?: Record<string, unknown> | string } };
    };
    const details = axiosErr?.response?.data?.details;
    if (details && typeof details === 'object') {
      const firstVal = Object.values(details)[0];
      if (Array.isArray(firstVal) && firstVal.length > 0) return String(firstVal[0]);
      if (typeof firstVal === 'string') return firstVal;
    }
    if (typeof details === 'string' && details.trim()) return details;
    return axiosErr?.response?.data?.error || fallback;
  };

  const handleProfileSave = async (e: FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);
    try {
      await updateProfileApi(profileForm);
      await refreshProfile();
      setMessage('Profile updated successfully.');
    } catch {
      setError('Failed to update profile.');
    }
  };

  const handlePasswordSave = async (e: FormEvent) => {
    e.preventDefault();
    setMessage(null);
    setError(null);

    if (pwForm.new_password.length < 8) {
      setError('New password must be at least 8 characters long.');
      return;
    }
    if (pwForm.new_password === pwForm.current_password) {
      setError('New password must be different from your current password.');
      return;
    }
    if (pwForm.new_password !== pwForm.new_password_confirm) {
      setError('New password and confirmation do not match.');
      return;
    }

    setUpdatingPassword(true);
    try {
      const res = await changePasswordApi(pwForm);
      setPwForm({ current_password: '', new_password: '', new_password_confirm: '' });
      setMessage(res.detail || 'Password updated successfully.');
    } catch (err) {
      setError(
        extractApiError(err, 'Password update failed. Check current password and requirements.')
      );
    } finally {
      setUpdatingPassword(false);
    }
  };

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight">User Settings</h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Manage your profile, appearance theme, security, and role permissions.
        </p>
      </div>

      {message && (
        <div
          role="status"
          className="rounded-xl border border-emerald-200 bg-emerald-50 p-3.5 text-sm text-emerald-800 dark:border-emerald-900 dark:bg-emerald-950/40 dark:text-emerald-300"
        >
          {message}
        </div>
      )}
      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-200 bg-rose-50 p-3.5 text-sm text-rose-700 dark:border-rose-900 dark:bg-rose-950/40 dark:text-rose-300"
        >
          {error}
        </div>
      )}

      {/* Role & Theme */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <div className="rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <p className="text-xs font-semibold uppercase text-slate-500">Assigned Role</p>
          <p className="mt-1 text-lg font-bold">{user?.role?.name || 'Standard User'}</p>
          <p className="mt-1 text-xs text-slate-500">{user?.role?.description}</p>
        </div>
        <div className="flex items-center justify-between rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900">
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500">Theme</p>
            <p className="mt-1 text-lg font-bold capitalize">{theme} Mode</p>
          </div>
          <button
            type="button"
            onClick={toggleTheme}
            className="rounded-lg bg-indigo-600 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-700"
          >
            Switch to {theme === 'light' ? 'Dark' : 'Light'}
          </button>
        </div>
      </div>

      {/* Profile Form */}
      <form
        onSubmit={handleProfileSave}
        className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
      >
        <h2 className="text-base font-semibold">Profile Information</h2>
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
          <input
            type="text"
            placeholder="First name"
            value={profileForm.first_name}
            onChange={(e) => setProfileForm({ ...profileForm, first_name: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <input
            type="text"
            placeholder="Last name"
            value={profileForm.last_name}
            onChange={(e) => setProfileForm({ ...profileForm, last_name: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <input
            type="text"
            placeholder="Job title"
            value={profileForm.job_title}
            onChange={(e) => setProfileForm({ ...profileForm, job_title: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <input
            type="text"
            placeholder="Department"
            value={profileForm.department}
            onChange={(e) => setProfileForm({ ...profileForm, department: e.target.value })}
            className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
        </div>
        <button
          type="submit"
          className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700"
        >
          Save Profile
        </button>
      </form>

      {/* Password Form */}
      <form
        onSubmit={handlePasswordSave}
        className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 dark:border-slate-800 dark:bg-slate-900"
      >
        <h2 className="text-base font-semibold">Security — Change Password</h2>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
          <PasswordInput
            required
            placeholder="Current password"
            value={pwForm.current_password}
            onChange={(e) => setPwForm({ ...pwForm, current_password: e.target.value })}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <PasswordInput
            required
            placeholder="New password"
            value={pwForm.new_password}
            onChange={(e) => setPwForm({ ...pwForm, new_password: e.target.value })}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
          <PasswordInput
            required
            placeholder="Confirm new password"
            value={pwForm.new_password_confirm}
            onChange={(e) => setPwForm({ ...pwForm, new_password_confirm: e.target.value })}
            className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm dark:border-slate-700 dark:bg-slate-800"
          />
        </div>
        <button
          type="submit"
          disabled={updatingPassword}
          className="rounded-lg bg-slate-900 px-4 py-2 text-sm font-semibold text-white hover:bg-slate-800 disabled:opacity-60 dark:bg-indigo-600"
        >
          {updatingPassword ? 'Updating...' : 'Update Password'}
        </button>
      </form>

      {/* Account Session — Logout */}
      <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-rose-200 bg-white p-5 dark:border-rose-900/50 dark:bg-slate-900">
        <div>
          <h2 className="text-base font-semibold">Session Management</h2>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Sign out of your {user?.role?.name || 'platform'} account on this device.
          </p>
        </div>
        <button
          type="button"
          onClick={async () => {
            await logout();
            navigate('/login');
          }}
          className="inline-flex items-center gap-2 rounded-lg bg-rose-600 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-rose-700"
        >
          <LogOut className="h-4 w-4" />
          Logout
        </button>
      </div>
    </div>
  );
}

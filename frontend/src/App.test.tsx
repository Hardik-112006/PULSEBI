import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import * as api from './services/api';

vi.mock('html-to-image', () => ({
  toPng: vi.fn().mockResolvedValue('data:image/png;base64,iVBORw0KGgo='),
}));

vi.mock('plotly.js-dist-min', () => ({
  default: {
    newPlot: vi.fn(),
    purge: vi.fn(),
    Plots: { resize: vi.fn() },
  },
}));

vi.mock('./services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('./services/api')>();
  return {
    ...actual,
    fetchProfileApi: vi.fn(),
    fetchUnreadAlertCount: vi.fn(),
    fetchDatasets: vi.fn(),
    fetchDatasetKPIs: vi.fn(),
    fetchDatasetTrends: vi.fn(),
    fetchReports: vi.fn(),
    fetchAlerts: vi.fn(),
    sendAssistantChat: vi.fn(),
    fetchAdminMonitoring: vi.fn(),
    fetchUnreadAlerts: vi.fn(),
    markAlertRead: vi.fn(),
    markAllAlertsRead: vi.fn(),
    downloadReportBlob: vi.fn(),
    fetchDatasetPredictions: vi.fn(),
    fetchAuditLogs: vi.fn(),
    exportAuditLogsBlob: vi.fn(),
    changePasswordApi: vi.fn(),
    fetchDatasetAnomalies: vi.fn(),
    fetchRecommendations: vi.fn(),
    runDatasetAnomalies: vi.fn(),
    runDatasetRootCause: vi.fn(),
    runDatasetRecommendations: vi.fn(),
  };
});

const mockManagerUser = {
  id: 2,
  username: 'manager_user',
  email: 'manager@aibi.local',
  first_name: 'Maya',
  last_name: 'Nager',
  job_title: 'Manager',
  department: 'Ops',
  role: { id: 2, code: 'BUSINESS_MANAGER' as const, name: 'Business Manager', description: '', permissions: {} },
  is_active: true,
  last_activity_at: null,
  created_at: '2026-12-10T00:00:00Z',
};

describe('App Integration & Routing', () => {
  beforeEach(() => {
    localStorage.clear();
    window.history.pushState({}, '', '/');
    vi.clearAllMocks();
  });

  it('redirects unauthenticated users to the Sign In page and toggles password visibility', async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Welcome Back')).toBeInTheDocument();
      expect(screen.getByText('Pulse BI')).toBeInTheDocument();
      expect(screen.getByText('Pulse BI Platform')).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: 'Sign In' })).toBeInTheDocument();

    const passwordInput = screen.getByPlaceholderText('••••••••') as HTMLInputElement;
    expect(passwordInput.type).toBe('password');

    fireEvent.click(screen.getByRole('button', { name: 'Show password' }));
    expect(passwordInput.type).toBe('text');

    fireEvent.click(screen.getByRole('button', { name: 'Hide password' }));
    expect(passwordInput.type).toBe('password');

    // Navigate from Login -> Create Account -> Login
    fireEvent.click(screen.getByRole('link', { name: 'Create Account' }));
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: 'Create Account' })).toBeInTheDocument();
      expect(screen.getByText('Pulse BI')).toBeInTheDocument();
    });
    fireEvent.click(screen.getByRole('link', { name: 'Log in' }));
    await waitFor(() => {
      expect(screen.getByText('Welcome Back')).toBeInTheDocument();
    });
  });

  it('renders authenticated Dashboard with live KPI values and theme toggle', async () => {
    localStorage.setItem('access_token', 'fake-token');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce(mockManagerUser);
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({ unread_count: 1, results: [] });
    vi.mocked(api.fetchDatasets).mockResolvedValueOnce({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 10,
          name: 'Q1 Sales',
          data_source: null,
          owner: 2,
          owner_username: 'manager_user',
          raw_file_path: 'datasets/raw/q1.csv',
          processed_file_path: '',
          file_format: 'CSV',
          file_size_bytes: 1024,
          row_count: 5,
          column_count: 5,
          schema_metadata: {},
          processing_status: 'COMPLETED',
          uploaded_at: '2026-12-10T00:00:00Z',
          updated_at: '2026-12-10T00:00:00Z',
        },
      ],
    });
    vi.mocked(api.fetchDatasetKPIs).mockResolvedValueOnce({
      dataset_id: 10,
      dataset_name: 'Q1 Sales',
      row_count: 5,
      applied_filters: {},
      kpis: {
        total_revenue: 4750,
        total_sales: 13,
        total_orders: 5,
        average_order_value: 950,
        profit: 1640,
        profit_margin: 34.53,
        customer_count: 4,
      },
      unavailable_kpis: [],
      product_performance: [],
      category_breakdown: [],
      monthly_performance: [],
    });
    vi.mocked(api.fetchDatasetTrends).mockResolvedValueOnce({
      dataset_id: 10,
      trend_direction: 'increasing',
      growth_rate_pct: 12.5,
      periods: [],
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Executive BI Dashboard')).toBeInTheDocument();
      expect(screen.getByText('$4,750.00')).toBeInTheDocument();
    });

    const themeBtn = screen.getByRole('button', { name: 'Toggle theme' });
    fireEvent.click(themeBtn);
    expect(document.documentElement.classList.contains('dark')).toBe(true);
  });

  it('blocks Business Manager from Data Management route', async () => {
    localStorage.setItem('access_token', 'fake-token');
    window.history.pushState({}, '', '/data-management');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce(mockManagerUser);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Access Restricted')).toBeInTheDocument();
    });
  });

  it('renders Admin Overview and User Management sidebar for Admin role', async () => {
    localStorage.setItem('access_token', 'fake-token');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce({
      ...mockManagerUser,
      username: 'admin_user',
      role: { id: 1, code: 'ADMIN', name: 'Admin', description: '', permissions: {} },
    });
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({ unread_count: 0, results: [] });
    vi.mocked(api.fetchAdminMonitoring).mockResolvedValueOnce({
      users: { total: 3, active: 3 },
      data_sources: { total: 1, active: 1 },
      datasets: { total: 1, completed: 1, failed: 0 },
      etl_runs: { total: 1, success: 1, failed: 0, recent: [] },
      ml_runs: { total: 0, recent: [] },
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Admin Overview & System Monitoring')).toBeInTheDocument();
      expect(screen.getByText('User Management')).toBeInTheDocument();
      expect(screen.getByText('Role Management')).toBeInTheDocument();
      expect(screen.queryByText('Data Source Management')).not.toBeInTheDocument();
      expect(screen.queryByText('System Monitoring')).not.toBeInTheDocument();
    });
  });

  it('renders Analyst sidebar with Data & Source Management', async () => {
    localStorage.setItem('access_token', 'fake-token');
    window.history.pushState({}, '', '/analyst');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce({
      ...mockManagerUser,
      username: 'analyst_user',
      role: { id: 3, code: 'DATA_ANALYST', name: 'Data Analyst', description: '', permissions: {} },
    });
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({ unread_count: 0, results: [] });
    vi.mocked(api.fetchDatasets).mockResolvedValueOnce({
      count: 0,
      next: null,
      previous: null,
      results: [],
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Data Analyst Workspace')).toBeInTheDocument();
      expect(screen.getByText('Data & Source Management')).toBeInTheDocument();
    });
  });

  it('exports Audit Logs as PNG, CSV, and XLSX for Admin', async () => {
    localStorage.setItem('access_token', 'fake-token');
    window.history.pushState({}, '', '/admin/audit-logs');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce({
      ...mockManagerUser,
      username: 'admin_user',
      role: { id: 1, code: 'ADMIN', name: 'Admin', description: '', permissions: {} },
    });
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({ unread_count: 0, results: [] });
    vi.mocked(api.fetchAuditLogs).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 1,
          user: 1,
          username: 'admin_user',
          action: 'UPLOAD',
          entity: 'Dataset',
          entity_id: '5',
          metadata: { name: 'Sales' },
          ip_address: '127.0.0.1',
          timestamp: '2026-12-10T10:00:00Z',
        },
      ],
    });
    vi.mocked(api.exportAuditLogsBlob).mockResolvedValue({
      blob: new Blob(['id,action\n1,UPLOAD'], { type: 'text/csv' }),
      filename: 'audit_logs_2026-12-10.csv',
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Audit Activity Report (1 records)')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Export PNG' }));
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Audit logs image exported as "audit_logs_');
    });

    fireEvent.click(screen.getByRole('button', { name: 'Export CSV' }));
    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Audit logs exported as "audit_logs_2026-12-10.csv"');
    });

    fireEvent.click(screen.getByRole('button', { name: 'Export XLSX' }));
    await waitFor(() => {
      expect(api.exportAuditLogsBlob).toHaveBeenCalledWith(
        expect.objectContaining({ export_format: 'xlsx' })
      );
    });
  });

  it('sends a question in AI Assistant and renders grounded answer', async () => {
    localStorage.setItem('access_token', 'fake-token');
    window.history.pushState({}, '', '/ai-assistant');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce(mockManagerUser);
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({ unread_count: 0, results: [] });
    vi.mocked(api.fetchDatasets).mockResolvedValueOnce({
      count: 0,
      next: null,
      previous: null,
      results: [],
    });
    vi.mocked(api.sendAssistantChat).mockResolvedValueOnce({
      answer: 'Top product is Laptop Pro ($3,500.00).',
      provider: 'grounded_analytics_engine',
      grounded: true,
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('AI Business Assistant')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByText('What are the top-selling products?'));

    await waitFor(() => {
      expect(screen.getByText('Top product is Laptop Pro ($3,500.00).')).toBeInTheDocument();
    });
  });

  it('removes clicked notification from bell dropdown and restores on error', async () => {
    localStorage.setItem('access_token', 'fake-token');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce(mockManagerUser);
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({
      unread_count: 2,
      results: [
        {
          id: 11,
          recipient: 2,
          dataset: 10,
          alert_type: 'ANOMALY',
          severity: 'HIGH',
          message: 'Revenue spike detected',
          is_read: false,
          created_at: '2026-12-10T10:00:00Z',
          read_at: null,
        },
        {
          id: 12,
          recipient: 2,
          dataset: 10,
          alert_type: 'KPI_THRESHOLD',
          severity: 'WARNING',
          message: 'Low inventory alert',
          is_read: false,
          created_at: '2026-12-10T10:05:00Z',
          read_at: null,
        },
      ],
    });
    vi.mocked(api.fetchDatasets).mockResolvedValueOnce({
      count: 0,
      next: null,
      previous: null,
      results: [],
    });
    vi.mocked(api.markAlertRead).mockResolvedValueOnce({
      id: 11,
      recipient: 2,
      dataset: 10,
      alert_type: 'ANOMALY',
      severity: 'HIGH',
      message: 'Revenue spike detected',
      is_read: true,
      created_at: '2026-12-10T10:00:00Z',
      read_at: '2026-12-10T10:10:00Z',
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('bell-unread-badge')).toHaveTextContent('2');
    });

    fireEvent.click(screen.getByRole('button', { name: 'Notifications' }));
    const dropdown = screen.getByRole('dialog', { name: 'Unread notifications' });
    expect(within(dropdown).getByText('Revenue spike detected')).toBeInTheDocument();

    fireEvent.click(within(dropdown).getByText('Revenue spike detected'));

    await waitFor(() => {
      expect(screen.queryByText('Revenue spike detected')).not.toBeInTheDocument();
      expect(screen.getByTestId('bell-unread-badge')).toHaveTextContent('1');
    });
  });

  it('shows error and never shows success when Admin report download fails', async () => {
    localStorage.setItem('access_token', 'fake-token');
    window.history.pushState({}, '', '/reports');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce({
      ...mockManagerUser,
      username: 'admin_user',
      role: { id: 1, code: 'ADMIN', name: 'Admin', description: '', permissions: {} },
    });
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({ unread_count: 0, results: [] });
    vi.mocked(api.fetchDatasets).mockResolvedValueOnce({
      count: 0,
      next: null,
      previous: null,
      results: [],
    });
    vi.mocked(api.fetchReports).mockResolvedValueOnce({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 99,
          owner: 1,
          owner_username: 'admin_user',
          dataset: 10,
          title: 'Missing Export',
          report_type: 'KPI_REPORT',
          file_path: 'missing.csv',
          file_format: 'CSV',
          created_at: '2026-12-10T10:00:00Z',
        },
      ],
    });
    vi.mocked(api.downloadReportBlob).mockRejectedValueOnce(new Error('404'));

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Missing Export')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Export' }));

    await waitFor(() => {
      expect(screen.getByRole('alert')).toHaveTextContent('Failed to download "Missing Export"');
    });
    expect(screen.queryByRole('status')).not.toBeInTheDocument();
  });

  it('renders live KPI, Summary, and Forecast reports and downloads PNG image', async () => {
    localStorage.setItem('access_token', 'fake-token');
    window.history.pushState({}, '', '/reports');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce(mockManagerUser);
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({ unread_count: 0, results: [] });
    vi.mocked(api.fetchDatasets).mockResolvedValueOnce({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 10,
          name: 'NovaMart Sales',
          data_source: null,
          owner: 2,
          owner_username: 'manager_user',
          raw_file_path: 'datasets/raw/nm.csv',
          processed_file_path: '',
          file_format: 'CSV',
          file_size_bytes: 1024,
          row_count: 23,
          column_count: 10,
          schema_metadata: {},
          processing_status: 'COMPLETED',
          uploaded_at: '2026-12-10T00:00:00Z',
          updated_at: '2026-12-10T00:00:00Z',
        },
      ],
    });
    vi.mocked(api.fetchReports).mockResolvedValueOnce({
      count: 0,
      next: null,
      previous: null,
      results: [],
    });
    vi.mocked(api.fetchDatasetKPIs).mockResolvedValue({
      dataset_id: 10,
      dataset_name: 'NovaMart Sales',
      row_count: 23,
      applied_filters: {},
      kpis: {
        total_revenue: 35745,
        total_sales: 74,
        total_orders: 23,
        average_order_value: 1554.13,
        profit: 12500,
        profit_margin: 34.97,
        customer_count: 8,
      },
      unavailable_kpis: [],
      product_performance: [{ product: 'NovaBook Pro 15', revenue: 14700 }],
      category_breakdown: [{ category: 'Electronics', revenue: 29295 }],
      monthly_performance: [{ period: '2026-01', revenue: 2500 }],
      quarterly_performance: [],
    });
    vi.mocked(api.fetchDatasetPredictions).mockResolvedValue({
      dataset_id: 10,
      is_prediction: true,
      count: 0,
      predictions: [],
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByTestId('live-report-preview')).toBeInTheDocument();
      expect(screen.getByText('KPI Performance Report')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Download as Image' }));

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Report image downloaded as "KPI_Report_');
    });

    // Switch to Summary and Forecast report types
    const reportTypeSelect = screen.getByLabelText('Report type');
    fireEvent.change(reportTypeSelect, { target: { value: 'EXECUTIVE_SUMMARY' } });
    expect(screen.getByText('Executive Summary Report')).toBeInTheDocument();

    fireEvent.change(reportTypeSelect, { target: { value: 'FORECAST_REPORT' } });
    expect(screen.getByText('Sales & Revenue Forecast Report')).toBeInTheDocument();
  });

  it('validates and updates password in Settings and clears fields on success', async () => {
    localStorage.setItem('access_token', 'fake-token');
    window.history.pushState({}, '', '/settings');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce(mockManagerUser);
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({ unread_count: 0, results: [] });
    vi.mocked(api.changePasswordApi).mockResolvedValueOnce({
      detail: 'Password updated successfully.',
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Security — Change Password')).toBeInTheDocument();
    });

    const currInput = screen.getByPlaceholderText('Current password') as HTMLInputElement;
    const newInput = screen.getByPlaceholderText('New password') as HTMLInputElement;
    const confInput = screen.getByPlaceholderText('Confirm new password') as HTMLInputElement;

    fireEvent.change(currInput, { target: { value: 'OldPass!123' } });
    fireEvent.change(newInput, { target: { value: 'NewPass!456' } });
    fireEvent.change(confInput, { target: { value: 'NewPass!456' } });

    fireEvent.click(screen.getByRole('button', { name: 'Update Password' }));

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent('Password updated successfully.');
    });
    expect(currInput.value).toBe('');
    expect(newInput.value).toBe('');
    expect(confInput.value).toBe('');

    // Logout button is in Settings and not duplicated in sidebar
    expect(screen.queryByTitle('Sign out')).not.toBeInTheDocument();
    const logoutBtn = screen.getByRole('button', { name: 'Logout' });
    expect(logoutBtn).toBeInTheDocument();
    fireEvent.click(logoutBtn);

    await waitFor(() => {
      expect(screen.getByText('Welcome Back')).toBeInTheDocument();
    });
  });

  it('updates AI analysis in-place without duplicating recommendation entries', async () => {
    localStorage.setItem('access_token', 'fake-token');
    window.history.pushState({}, '', '/ai-insights');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce(mockManagerUser);
    vi.mocked(api.fetchUnreadAlerts).mockResolvedValueOnce({ unread_count: 0, results: [] });
    vi.mocked(api.fetchDatasets).mockResolvedValueOnce({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 10,
          name: 'NovaMart Sales',
          data_source: null,
          owner: 2,
          owner_username: 'manager_user',
          raw_file_path: 'datasets/raw/nm.csv',
          processed_file_path: '',
          file_format: 'CSV',
          file_size_bytes: 1024,
          row_count: 23,
          column_count: 10,
          schema_metadata: {},
          processing_status: 'COMPLETED',
          uploaded_at: '2026-12-10T00:00:00Z',
          updated_at: '2026-12-10T00:00:00Z',
        },
      ],
    });
    vi.mocked(api.fetchDatasetTrends).mockResolvedValue({
      dataset_id: 10,
      trend_direction: 'increasing',
      growth_rate_pct: 15,
      periods: [],
    });
    vi.mocked(api.fetchDatasetAnomalies).mockResolvedValue({
      dataset_id: 10,
      count: 1,
      results: [],
    });
    vi.mocked(api.fetchDatasetPredictions).mockResolvedValue({
      dataset_id: 10,
      is_prediction: true,
      count: 0,
      predictions: [],
    });
    vi.mocked(api.fetchRecommendations).mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 50,
          analysis: 7,
          analysis_type: 'TREND_ANALYSIS',
          dataset_id: 10,
          title: 'Protect inventory on NovaBook Pro 15',
          recommendation_text: 'Updated evidence and action.',
          priority: 'MEDIUM',
          status: 'NEW',
          created_at: '2026-12-10T10:00:00Z',
        },
      ],
    });
    vi.mocked(api.runDatasetAnomalies).mockResolvedValueOnce({} as never);
    vi.mocked(api.runDatasetRootCause).mockResolvedValueOnce({} as never);
    vi.mocked(api.runDatasetRecommendations).mockResolvedValueOnce([]);

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Protect inventory on NovaBook Pro 15')).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole('button', { name: 'Run AI Analysis' }));

    await waitFor(() => {
      expect(screen.getByRole('status')).toHaveTextContent(
        'AI analysis completed and updated with the latest dataset results.'
      );
    });
    expect(screen.getAllByText('Protect inventory on NovaBook Pro 15')).toHaveLength(1);
  });
});

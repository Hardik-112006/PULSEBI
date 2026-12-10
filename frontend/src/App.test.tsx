import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from './App';
import * as api from './services/api';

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

  it('redirects unauthenticated users to the Sign In page', async () => {
    render(<App />);

    await waitFor(() => {
      expect(screen.getByText('Sign in to PulseBI')).toBeInTheDocument();
    });
    expect(screen.getByRole('button', { name: 'Sign In' })).toBeInTheDocument();
  });

  it('renders authenticated Dashboard with live KPI values and theme toggle', async () => {
    localStorage.setItem('access_token', 'fake-token');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce(mockManagerUser);
    vi.mocked(api.fetchUnreadAlertCount).mockResolvedValueOnce(1);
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
    vi.mocked(api.fetchUnreadAlertCount).mockResolvedValueOnce(0);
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
    });
  });

  it('sends a question in AI Assistant and renders grounded answer', async () => {
    localStorage.setItem('access_token', 'fake-token');
    window.history.pushState({}, '', '/ai-assistant');
    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce(mockManagerUser);
    vi.mocked(api.fetchUnreadAlertCount).mockResolvedValueOnce(0);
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
});

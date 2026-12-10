import { render, screen, waitFor } from '@testing-library/react';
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
  };
});

describe('App', () => {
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

  it('renders authenticated Dashboard with live KPI values from API', async () => {
    localStorage.setItem('access_token', 'fake-token');

    vi.mocked(api.fetchProfileApi).mockResolvedValueOnce({
      id: 1,
      username: 'analyst_user',
      email: 'analyst@aibi.local',
      first_name: 'Ana',
      last_name: 'Lyst',
      job_title: 'Analyst',
      department: 'BI',
      role: { id: 1, code: 'DATA_ANALYST', name: 'Data Analyst', description: '', permissions: {} },
      is_active: true,
      last_activity_at: null,
      created_at: '2026-12-10T00:00:00Z',
    });

    vi.mocked(api.fetchUnreadAlertCount).mockResolvedValueOnce(2);
    vi.mocked(api.fetchDatasets).mockResolvedValueOnce({
      count: 1,
      next: null,
      previous: null,
      results: [
        {
          id: 10,
          name: 'Q1 Sales',
          data_source: null,
          owner: 1,
          owner_username: 'analyst_user',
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
    });
    await waitFor(() => {
      expect(screen.getByText('$4,750.00')).toBeInTheDocument();
    });
  });
});

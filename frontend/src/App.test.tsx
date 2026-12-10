import { render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import App from './App';
import * as api from './services/api';

describe('App', () => {
  it('renders platform title and displays connected backend health status', async () => {
    vi.spyOn(api, 'fetchHealthStatus').mockResolvedValueOnce({
      status: 'ok',
      service: 'AI-Driven Business Intelligence Dashboard API',
      version: '0.1.0',
      database: 'connected',
      timestamp: '2026-12-10T14:00:00Z',
    });

    render(<App />);

    expect(
      screen.getByText('AI-Driven Business Intelligence Dashboard')
    ).toBeInTheDocument();

    await waitFor(() => {
      expect(screen.getByText('Backend Connected')).toBeInTheDocument();
    });

    expect(screen.getByText('connected')).toBeInTheDocument();
  });
});

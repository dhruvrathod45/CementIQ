import React from 'react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SettingsPage } from '@/pages/SettingsPage';
import { ThemeProvider } from '@/context/ThemeContext';

const apiMocks = vi.hoisted(() => ({
  modelMetrics: vi.fn(),
  simulatorStatus: vi.fn(),
}));

vi.mock('@/context/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 1,
      email: 'admin@example.test',
      full_name: 'Dhruv Alpesh Rathod',
      role: 'Administrator',
      permissions: ['equipment:read'],
      is_active: true,
      created_at: '2026-01-01T00:00:00Z',
    },
  }),
}));

vi.mock('@/services/api', () => ({
  predictionsApi: { modelMetrics: apiMocks.modelMetrics },
  simulatorApi: { status: apiMocks.simulatorStatus },
}));

describe('SettingsPage', () => {
  beforeEach(() => {
    localStorage.clear();
    apiMocks.modelMetrics.mockResolvedValue({
      selected_model: 'Random Forest',
      model_version: '1.0.0',
    });
    apiMocks.simulatorStatus.mockResolvedValue({
      running: false,
      interval_seconds: 5,
      ticks_completed: 0,
      started_at: null,
      last_tick_at: null,
      is_simulated: true,
    });
  });

  it('shows the authenticated profile and changes the saved appearance preference', async () => {
    const user = userEvent.setup();
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <ThemeProvider>
        <QueryClientProvider client={queryClient}>
          <SettingsPage />
        </QueryClientProvider>
      </ThemeProvider>,
    );

    expect(await screen.findByText('Dhruv Alpesh Rathod')).toBeInTheDocument();
    expect(await screen.findByText('Random Forest (v1.0.0)')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Switch to light theme' }));
    expect(localStorage.getItem('cementiq_theme')).toBe('light');
  });
});

import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AppShell } from '@/components/layout/AppShell';
import { ThemeProvider } from '@/context/ThemeContext';
import { ToastProvider } from '@/context/ToastContext';

vi.mock('@/context/AuthContext', () => ({
  useAuth: () => ({
    user: {
      id: 1,
      email: 'admin@cementiq.example.com',
      full_name: 'Dhruv Alpesh Rathod',
      role: 'Administrator',
      permissions: ['equipment:read', 'alerts:manage'],
      is_active: true,
      created_at: new Date().toISOString(),
    },
    logout: vi.fn().mockResolvedValue(undefined),
    isAuthenticated: true,
    isLoading: false,
    hasPermission: () => true,
  }),
}));

vi.mock('@/services/api', async (importOriginal) => {
  const actual = await importOriginal<typeof import('@/services/api')>();
  return {
    ...actual,
    alertsApi: {
      ...actual.alertsApi,
      list: vi
        .fn()
        .mockResolvedValue({ items: [], total: 2, page: 1, page_size: 5, total_pages: 1 }),
    },
  };
});

describe('AppShell navigation & demo disclosures', () => {
  it('renders all 10 required sidebar links and API-backed profile actions', async () => {
    const user = userEvent.setup();
    const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={qc}>
        <ToastProvider>
          <ThemeProvider>
            <MemoryRouter initialEntries={['/']}>
              <Routes>
                <Route path="/" element={<AppShell />}>
                  <Route index element={<div>Overview Outlet</div>} />
                </Route>
              </Routes>
            </MemoryRouter>
          </ThemeProvider>
        </ToastProvider>
      </QueryClientProvider>,
    );

    const expectedLinks = [
      /^Overview$/i,
      /^Plant Operations$/i,
      /^Equipment Registry$/i,
      /^Predictive Maintenance$/i,
      /^Sensor Monitoring$/i,
      /^Energy & Production$/i,
      /^Maintenance Management$/i,
      /^Alerts & Incidents/i,
      /^Reports & Analytics$/i,
      /^Settings$/i,
    ];
    for (const pattern of expectedLinks) {
      expect(screen.getByRole('link', { name: pattern })).toBeInTheDocument();
    }
    expect(screen.getByText(/DEMO \/ SIMULATED DATA/i)).toBeInTheDocument();
    expect(screen.getByText('Dhruv Alpesh Rathod')).toBeInTheDocument();
    expect(screen.getByText('Administrator')).toBeInTheDocument();

    await user.click(screen.getByRole('button', { name: 'Open profile menu' }));
    expect(screen.getByRole('menu')).toBeInTheDocument();
    expect(screen.getByRole('menuitem', { name: /profile & settings/i })).toBeInTheDocument();
    expect(screen.getByRole('menuitem', { name: /sign out/i })).toBeInTheDocument();
  });
});

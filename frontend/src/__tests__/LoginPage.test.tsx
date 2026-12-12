import React from 'react';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { LoginPage } from '@/pages/LoginPage';
import { ToastProvider } from '@/context/ToastContext';

const { mockLogin, mockDemoAccounts } = vi.hoisted(() => ({
  mockLogin: vi.fn(),
  mockDemoAccounts: vi.fn(),
}));

vi.mock('@/context/AuthContext', () => ({
  useAuth: () => ({
    login: mockLogin,
    logout: vi.fn(),
    user: null,
    isAuthenticated: false,
    isLoading: false,
    hasPermission: () => false,
  }),
}));

vi.mock('@/services/api', () => ({
  authApi: {
    demoAccounts: mockDemoAccounts,
  },
}));

describe('LoginPage', () => {
  afterEach(() => {
    vi.unstubAllEnvs();
  });

  beforeEach(() => {
    vi.stubEnv('DEV', true);
    mockLogin.mockReset();
    mockDemoAccounts.mockReset().mockResolvedValue([
      {
        email: 'admin@cementiq.example.com',
        password: 'CementIQ!Admin2026',
        role: 'Administrator',
        access_level: 'Full access, including equipment deletion',
      },
    ]);
  });

  it('validates the form and submits credentials entered by the user', async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ToastProvider>
          <LoginPage />
        </ToastProvider>
      </MemoryRouter>,
    );

    expect(screen.getByText(/DEMO ENVIRONMENT/i)).toBeInTheDocument();
    expect(screen.getByText(/Change demo passwords before production use/i)).toBeInTheDocument();

    expect(mockDemoAccounts).toHaveBeenCalledTimes(1);
    await user.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => {
      expect(screen.getByText(/valid email address/i)).toBeInTheDocument();
    });

    expect(await screen.findByText('admin@cementiq.example.com')).toBeInTheDocument();
    expect(screen.getByText('CementIQ!Admin2026')).toBeInTheDocument();
    expect(screen.getByText('Full access, including equipment deletion')).toBeInTheDocument();
    await user.click(screen.getByRole('button', { name: /use account/i }));
    expect(screen.getByLabelText(/email address/i)).toHaveValue('admin@cementiq.example.com');
    expect(screen.getByLabelText(/password/i)).toHaveValue('CementIQ!Admin2026');
    await user.clear(screen.getByLabelText(/email address/i));
    await user.clear(screen.getByLabelText(/password/i));
    await user.type(screen.getByLabelText(/email address/i), 'admin@example.test');
    await user.type(screen.getByLabelText(/password/i), 'development-password');
    await user.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith('admin@example.test', 'development-password');
    });
  });

  it('redirects successful sign-ins to the overview dashboard', async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={['/login']}>
        <ToastProvider>
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/" element={<div>Overview Dashboard</div>} />
          </Routes>
        </ToastProvider>
      </MemoryRouter>,
    );

    await user.type(screen.getByLabelText(/email address/i), 'demo@example.test');
    await user.type(screen.getByLabelText(/password/i), 'development-password');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    expect(await screen.findByText('Overview Dashboard')).toBeInTheDocument();
  });

  it('does not request demo accounts or show the development section in production', async () => {
    const user = userEvent.setup();
    vi.stubEnv('DEV', false);
    mockLogin.mockResolvedValue(undefined);
    mockDemoAccounts.mockRejectedValue(new Error('Demo accounts unavailable'));

    render(
      <MemoryRouter>
        <ToastProvider>
          <LoginPage />
        </ToastProvider>
      </MemoryRouter>,
    );

    expect(mockDemoAccounts).not.toHaveBeenCalled();
    expect(
      screen.getByText(
        'CementIQ uses simulated educational plant telemetry and prototype ML models. It is intended as a demonstration platform.',
      ),
    ).toBeInTheDocument();
    expect(screen.queryByText(/DEMO ENVIRONMENT/i)).not.toBeInTheDocument();
    expect(
      screen.queryByText(/Change demo passwords before production use/i),
    ).not.toBeInTheDocument();
    expect(screen.queryByText('Development demo accounts')).not.toBeInTheDocument();
    expect(
      screen.queryByText(/Demo account details are unavailable/i),
    ).not.toBeInTheDocument();

    await user.type(screen.getByLabelText(/email address/i), 'user@example.test');
    await user.type(screen.getByLabelText(/password/i), 'valid-password');
    await user.click(screen.getByRole('button', { name: /sign in/i }));

    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith('user@example.test', 'valid-password');
    });
  });
});

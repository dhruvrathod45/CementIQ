import React from 'react';
import { describe, expect, it, vi } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { LoginPage } from '@/pages/LoginPage';
import { ToastProvider } from '@/context/ToastContext';

const mockLogin = vi.fn();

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

describe('LoginPage', () => {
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

    await user.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => {
      expect(screen.getByText(/valid email address/i)).toBeInTheDocument();
    });

    expect(screen.getByText(/browser does not prefill demo passwords/i)).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /administrator/i })).not.toBeInTheDocument();
    await user.type(screen.getByLabelText(/email address/i), 'admin@example.test');
    await user.type(screen.getByLabelText(/password/i), 'development-password');
    await user.click(screen.getByRole('button', { name: /sign in/i }));
    await waitFor(() => {
      expect(mockLogin).toHaveBeenCalledWith('admin@example.test', 'development-password');
    });
  });
});

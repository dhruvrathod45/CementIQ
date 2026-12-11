import React from 'react';
import { act, renderHook, waitFor } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider, useAuth } from '@/context/AuthContext';
import type { UserProfile } from '@/types/api';

const authMocks = vi.hoisted(() => ({
  login: vi.fn(),
  me: vi.fn(),
  logout: vi.fn(),
}));

vi.mock('@/services/api', () => ({
  authApi: authMocks,
}));

const profile: UserProfile = {
  id: 1,
  email: 'admin@cementiq.example.com',
  full_name: 'Dhruv Alpesh Rathod',
  role: 'Administrator',
  permissions: ['equipment:read'],
  is_active: true,
  created_at: '2026-01-01T00:00:00Z',
};

describe('AuthContext profile hydration', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.clearAllMocks();
  });

  it('uses the authenticated profile API instead of the login response profile', async () => {
    authMocks.login.mockResolvedValue({
      access_token: 'access-token',
      refresh_token: 'refresh-token',
      user: { ...profile, full_name: 'Stale login response name' },
    });
    authMocks.me.mockResolvedValue(profile);

    const wrapper = ({ children }: React.PropsWithChildren) => (
      <AuthProvider>{children}</AuthProvider>
    );
    const { result } = renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.isLoading).toBe(false));

    await act(async () => {
      await result.current.login(profile.email, 'password');
    });

    expect(result.current.user?.full_name).toBe('Dhruv Alpesh Rathod');
    expect(authMocks.me).toHaveBeenCalledTimes(1);
    expect(localStorage.getItem('cementiq_access_token')).toBe('access-token');
  });

  it('clears local tokens and reports server logout failures to the caller', async () => {
    localStorage.setItem('cementiq_access_token', 'access-token');
    localStorage.setItem('cementiq_refresh_token', 'refresh-token');
    authMocks.me.mockResolvedValue(profile);
    authMocks.logout.mockRejectedValue(new Error('offline'));

    const wrapper = ({ children }: React.PropsWithChildren) => (
      <AuthProvider>{children}</AuthProvider>
    );
    const { result } = renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.isLoading).toBe(false));

    await act(async () => {
      await expect(result.current.logout()).rejects.toThrow('offline');
    });

    expect(localStorage.getItem('cementiq_access_token')).toBeNull();
    expect(localStorage.getItem('cementiq_refresh_token')).toBeNull();
    expect(result.current.user).toBeNull();
  });
});

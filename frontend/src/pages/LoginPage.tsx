import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Factory, Lock, Mail, ShieldCheck } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { authApi } from '@/services/api';
import type { DemoAccount } from '@/types/api';

const loginSchema = z.object({
  email: z.string().email('Enter a valid email address'),
  password: z.string().min(6, 'Password must be at least 6 characters'),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();
  const [serverError, setServerError] = useState<string | null>(null);
  const [demoAccounts, setDemoAccounts] = useState<DemoAccount[]>([]);
  const [demoAccountsError, setDemoAccountsError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
  });

  useEffect(() => {
    if (!import.meta.env.DEV) return;

    let active = true;
    authApi
      .demoAccounts()
      .then((accounts) => {
        if (active) setDemoAccounts(accounts);
      })
      .catch(() => {
        if (active) {
          setDemoAccountsError(
            'Demo account details are unavailable. Check that the development API is running.',
          );
        }
      });
    return () => {
      active = false;
    };
  }, []);

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      await login(values.email, values.password);
      pushToast('Signed in to CementIQ', 'success');
      navigate('/');
    } catch (err: unknown) {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Authentication failed. Verify backend status and credentials.';
      setServerError(msg);
    }
  };

  return (
    <div className="flex min-h-screen items-center justify-center bg-charcoal-950 px-4 py-10">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center">
          <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-xl border border-gold-500/40 bg-gold-500/15">
            <Factory className="h-6 w-6 text-gold-400" />
          </div>
          <h1 className="mt-4 text-2xl font-bold tracking-tight text-slate-50">CementIQ</h1>
          <p className="mt-1 text-sm text-slate-400">
            AI-Powered Cement Plant Intelligence &amp; Predictive Maintenance
          </p>
        </div>

        <div className="rounded-xl border border-charcoal-700 bg-charcoal-850 p-6 shadow-2xl">
          <div className="mb-4 rounded-lg border border-amber-500/30 bg-amber-500/10 px-3 py-2 text-xs text-amber-300">
            {import.meta.env.DEV ? (
              <>
                <strong>DEMO ENVIRONMENT:</strong> Uses synthetic educational plant telemetry and
                prototype ML risk models. Change demo passwords before production use.
              </>
            ) : (
              <>
                CementIQ uses simulated educational plant telemetry and prototype ML models. It is
                intended as a demonstration platform.
              </>
            )}
          </div>

          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5" htmlFor="email">
                Email Address
              </label>
              <div className="relative">
                <Mail className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                <Input
                  id="email"
                  type="email"
                  placeholder="you@company.com"
                  className="pl-9"
                  {...register('email')}
                />
              </div>
              {errors.email && <p className="mt-1 text-xs text-red-400">{errors.email.message}</p>}
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5" htmlFor="password">
                Password
              </label>
              <div className="relative">
                <Lock className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
                <Input
                  id="password"
                  type="password"
                  placeholder="••••••••••••"
                  className="pl-9"
                  {...register('password')}
                />
              </div>
              {errors.password && (
                <p className="mt-1 text-xs text-red-400">{errors.password.message}</p>
              )}
            </div>

            {serverError && (
              <div className="rounded-lg border border-red-500/30 bg-red-500/10 px-3 py-2 text-xs text-red-300">
                {serverError}
              </div>
            )}

            <Button type="submit" className="w-full" disabled={isSubmitting}>
              {isSubmitting ? 'Authenticating...' : 'Sign In'}
            </Button>
          </form>

          {import.meta.env.DEV && (
            <div className="mt-6 border-t border-charcoal-700 pt-4">
              <p className="flex items-center gap-1.5 text-xs font-medium text-slate-300">
                <ShieldCheck className="h-3.5 w-3.5 text-gold-400" />
                Development demo accounts
              </p>
              <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
                Credentials are shown only for active development accounts. Enter them manually or
                select an account to fill the form.
              </p>
              {demoAccountsError && (
                <p role="status" className="mt-2 text-xs text-amber-300">
                  {demoAccountsError}
                </p>
              )}
              {demoAccounts.length > 0 && (
                <div className="mt-3 space-y-2" aria-label="Available demo accounts">
                  {demoAccounts.map((account) => (
                    <div
                      key={account.email}
                      className="rounded-lg border border-charcoal-700 bg-charcoal-900/60 p-3 text-xs"
                    >
                      <div className="flex items-start justify-between gap-3">
                        <div>
                          <p className="font-semibold text-slate-200">{account.role}</p>
                          <p className="mt-0.5 text-slate-400">{account.access_level}</p>
                        </div>
                        <button
                          type="button"
                          className="shrink-0 text-gold-400 hover:text-gold-300"
                          onClick={() => {
                            setValue('email', account.email);
                            setValue('password', account.password);
                          }}
                        >
                          Use account
                        </button>
                      </div>
                      <p className="mt-2 break-all text-slate-300">
                        Email: <code>{account.email}</code>
                      </p>
                      <p className="mt-1 break-all text-slate-300">
                        Password: <code>{account.password}</code>
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

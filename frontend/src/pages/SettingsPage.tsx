import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Shield, Sun, UserCheck } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { useAuth } from '@/context/AuthContext';
import { useTheme } from '@/context/ThemeContext';
import { predictionsApi, simulatorApi } from '@/services/api';

export const SettingsPage: React.FC = () => {
  const { user } = useAuth();
  const { theme } = useTheme();

  const simStatusQuery = useQuery({
    queryKey: ['settings-sim-status'],
    queryFn: () => simulatorApi.status(),
  });

  const mlMetaQuery = useQuery({
    queryKey: ['settings-ml-meta'],
    queryFn: () => predictionsApi.modelMetrics(),
  });
  const simStatus = simStatusQuery.data;
  const mlMeta = mlMetaQuery.data;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-50">Platform Settings &amp; User Profile</h1>
        <p className="text-xs text-slate-400">
          RBAC role permissions, ML prototype configuration, and synthetic data disclosures
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <UserCheck className="h-4 w-4 text-gold-400" />
              Authenticated Profile &amp; RBAC Permissions
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <p className="text-slate-400">Full Name</p>
                <p className="font-medium text-slate-100 mt-0.5">{user?.full_name}</p>
              </div>
              <div>
                <p className="text-slate-400">Email</p>
                <p className="font-medium text-slate-100 mt-0.5">{user?.email}</p>
              </div>
              <div>
                <p className="text-slate-400">Assigned Role</p>
                <Badge className="mt-1 text-gold-400 border-gold-500/40">{user?.role}</Badge>
              </div>
              <div>
                <p className="text-slate-400">Account Status</p>
                <Badge status={user?.is_active ? 'Operational' : 'Offline'} className="mt-1">
                  {user?.is_active ? 'Active' : 'Inactive'}
                </Badge>
              </div>
            </div>

            <div>
              <p className="text-xs text-slate-400 mb-2">Granted Permission Scopes</p>
              <div className="flex flex-wrap gap-1.5">
                {user?.permissions.map((perm) => (
                  <span
                    key={perm}
                    className="rounded border border-charcoal-600 bg-charcoal-900 px-2 py-0.5 font-mono text-[11px] text-slate-200"
                  >
                    {perm}
                  </span>
                ))}
              </div>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Sun className="h-4 w-4 text-gold-400" />
              Appearance
            </CardTitle>
          </CardHeader>
          <CardContent className="flex items-center justify-between gap-4">
            <div>
              <p className="text-sm font-medium text-slate-100">Color theme</p>
              <p className="mt-1 text-xs text-slate-400">
                {theme === 'dark' ? 'Dark industrial' : 'Light limestone'} theme · saved in this
                browser
              </p>
            </div>
            <ThemeToggle showLabel />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-gold-400" />
              Runtime Configuration &amp; Prototype Disclaimers
            </CardTitle>
          </CardHeader>
          <CardContent className="space-y-3 text-xs text-slate-300">
            <div className="flex justify-between border-b border-charcoal-700/60 pb-2">
              <span className="text-slate-400">Active ML Model</span>
              <span className="font-mono text-slate-100">
                {mlMetaQuery.isError
                  ? 'Unavailable'
                  : mlMetaQuery.isLoading
                    ? 'Loading...'
                    : `${mlMeta?.selected_model ?? 'Unknown'} (v${mlMeta?.model_version ?? 'unknown'})`}
              </span>
            </div>
            {mlMetaQuery.isError && (
              <div
                role="alert"
                className="flex items-center justify-between gap-3 text-xs text-critical-400"
              >
                Model metadata could not be loaded.
                <button
                  type="button"
                  className="underline"
                  onClick={() => void mlMetaQuery.refetch()}
                >
                  Retry
                </button>
              </div>
            )}
            <div className="flex justify-between border-b border-charcoal-700/60 pb-2">
              <span className="text-slate-400">Risk Thresholds (Med / High / Crit)</span>
              <span className="font-mono text-slate-100">30% / 60% / 80%</span>
            </div>
            <div className="flex justify-between border-b border-charcoal-700/60 pb-2">
              <span className="text-slate-400">Sensor Simulator Interval</span>
              <span className="font-mono text-slate-100">
                {simStatusQuery.isError
                  ? 'Unavailable'
                  : simStatusQuery.isLoading
                    ? 'Loading...'
                    : `${simStatus?.interval_seconds ?? '—'}s (${simStatus?.running ? 'Running' : 'Stopped'})`}
              </span>
            </div>
            {simStatusQuery.isError && (
              <div
                role="alert"
                className="flex items-center justify-between gap-3 text-xs text-critical-400"
              >
                Simulator status could not be loaded.
                <button
                  type="button"
                  className="underline"
                  onClick={() => void simStatusQuery.refetch()}
                >
                  Retry
                </button>
              </div>
            )}
            <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-[11px] text-amber-200 leading-relaxed">
              <strong>Disclaimer:</strong> CementIQ is an educational industrial AI prototype. All
              equipment metrics, energy records, production numbers, and sensor streams are
              synthetically generated and do not represent live or proprietary manufacturing
              infrastructure.
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

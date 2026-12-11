import React, { useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Factory,
  HeartPulse,
  RefreshCw,
  ShieldAlert,
  Zap,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Select } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { ErrorState } from '@/components/ui/StateDisplay';
import { useWebSocket } from '@/hooks/useWebSocket';
import { dashboardApi, equipmentApi } from '@/services/api';
import { formatDateTime, formatNumber, formatPercent } from '@/utils/formatters';

const RISK_COLORS: Record<string, string> = {
  LOW: 'rgb(var(--operational))',
  MEDIUM: 'rgb(var(--warning))',
  HIGH: 'rgb(var(--gold-500))',
  CRITICAL: 'rgb(var(--critical))',
};

export const OverviewPage: React.FC = () => {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [searchParams, setSearchParams] = useSearchParams();
  const plantSection = searchParams.get('plant_section') ?? '';
  const [equipmentId, setEquipmentId] = useState('');
  const [daysWindow, setDaysWindow] = useState('14');

  const endDate = new Date().toISOString().slice(0, 10);
  const startDate = new Date(Date.now() - Number(daysWindow) * 86400000).toISOString().slice(0, 10);

  const equipmentListQuery = useQuery({
    queryKey: ['equipment-filter-list'],
    queryFn: () => equipmentApi.list({ page_size: 50 }),
  });
  const equipmentList = equipmentListQuery.data;

  const {
    data: overview,
    isLoading: loadingOverview,
    error: overviewError,
    refetch: refetchOverview,
  } = useQuery({
    queryKey: ['dashboard-overview', plantSection, equipmentId],
    queryFn: () =>
      dashboardApi.overview({
        plant_section: plantSection || undefined,
        equipment_id: equipmentId || undefined,
      }),
  });

  const {
    data: analytics,
    isLoading: loadingAnalytics,
    error: analyticsError,
    refetch: refetchAnalytics,
  } = useQuery({
    queryKey: ['dashboard-analytics', startDate, endDate, plantSection, equipmentId],
    queryFn: () =>
      dashboardApi.analytics({
        start_date: startDate,
        end_date: endDate,
        plant_section: plantSection || undefined,
        equipment_id: equipmentId || undefined,
      }),
  });

  const { connected: wsConnected } = useWebSocket({
    path: '/ws/dashboard',
    onMessage: (msg: { type?: string }) => {
      if (msg.type === 'dashboard_update') {
        void queryClient.invalidateQueries({ queryKey: ['dashboard-overview'] });
        void queryClient.invalidateQueries({ queryKey: ['dashboard-analytics'] });
      }
    },
  });

  const handleRefresh = () => {
    void refetchOverview();
    void refetchAnalytics();
  };

  if (overviewError || analyticsError) {
    return (
      <ErrorState
        message="Failed to fetch plant dashboard metrics from backend API."
        onRetry={handleRefresh}
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Header & Filters */}
      <div className="flex flex-col gap-4 border-b border-charcoal-700/70 pb-5 lg:flex-row lg:items-end lg:justify-between">
        <div>
          <p className="mb-1 text-[10px] font-semibold uppercase tracking-[0.18em] text-gold-400">
            {overview?.plant_name ?? 'Loading plant data...'}
          </p>
          <h1 className="text-2xl font-semibold tracking-tight text-limestone">
            Plant Operations Overview
          </h1>
          <p className="mt-1.5 text-xs text-cement">
            {plantSection || 'All production lines'} · Updated{' '}
            {formatDateTime(overview?.last_updated)} ·
            <span className={wsConnected ? 'ml-1 text-operational-400' : 'ml-1 text-warning-500'}>
              {wsConnected ? 'Connected' : 'Reconnecting'}
            </span>
          </p>
        </div>

        {equipmentListQuery.isError && (
          <p role="alert" className="text-xs text-critical-400">
            Equipment filter options could not be loaded.{' '}
            <button
              type="button"
              className="underline"
              onClick={() => void equipmentListQuery.refetch()}
            >
              Retry
            </button>
          </p>
        )}

        <div className="flex flex-wrap items-center gap-2.5">
          <Select
            value={daysWindow}
            onChange={(e) => setDaysWindow(e.target.value)}
            aria-label="Date range"
            className="w-36"
          >
            <option value="7">Last 7 days</option>
            <option value="14">Last 14 days</option>
            <option value="30">Last 30 days</option>
          </Select>

          <Select
            value={plantSection}
            onChange={(e) => {
              const next = new URLSearchParams(searchParams);
              if (e.target.value) next.set('plant_section', e.target.value);
              else next.delete('plant_section');
              setSearchParams(next);
            }}
            aria-label="Plant section filter"
            className="w-48"
          >
            <option value="">All Plant Sections</option>
            <option value="Pyroprocessing">Pyroprocessing</option>
            <option value="Finish Grinding">Finish Grinding</option>
            <option value="Raw Meal Preparation">Raw Meal Preparation</option>
            <option value="Clinker Cooling">Clinker Cooling</option>
            <option value="Material Handling">Material Handling</option>
          </Select>

          <Select
            value={equipmentId}
            onChange={(e) => setEquipmentId(e.target.value)}
            aria-label="Equipment filter"
            className="w-48"
          >
            <option value="">All Equipment</option>
            {equipmentList?.items.map((eq) => (
              <option key={eq.id} value={eq.id}>
                {eq.id} — {eq.name}
              </option>
            ))}
          </Select>

          <Button variant="secondary" size="md" onClick={handleRefresh}>
            <RefreshCw className="h-4 w-4" />
            Refresh
          </Button>
        </div>
      </div>

      {/* KPI Cards */}
      {loadingOverview || !overview ? (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4 2xl:grid-cols-7">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-28" />
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4 2xl:grid-cols-7">
          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between text-slate-400">
                <span className="text-xs font-medium">Total Equipment</span>
                <Cpu className="h-4 w-4 text-gold-400" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-50">
                {overview.kpis.total_equipment}
              </p>
              <p className="mt-1 text-[11px] text-slate-400">Monitored assets</p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between text-slate-400">
                <span className="text-xs font-medium">Operational</span>
                <CheckCircle2 className="h-4 w-4 text-emerald-400" />
              </div>
              <p className="mt-2 text-2xl font-bold text-emerald-400">
                {overview.kpis.operational_equipment}
              </p>
              <p className="mt-1 text-[11px] text-slate-400">Healthy nominal state</p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between text-slate-400">
                <span className="text-xs font-medium">Equipment at Risk</span>
                <AlertTriangle className="h-4 w-4 text-amber-400" />
              </div>
              <p className="mt-2 text-2xl font-bold text-amber-400">
                {overview.kpis.equipment_at_risk}
              </p>
              <p className="mt-1 text-[11px] text-slate-400">Medium/High/Critical risk</p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between text-slate-400">
                <span className="text-xs font-medium">Critical Alerts</span>
                <ShieldAlert className="h-4 w-4 text-red-400" />
              </div>
              <p className="mt-2 text-2xl font-bold text-red-400">
                {overview.kpis.critical_alerts}
              </p>
              <p className="mt-1 text-[11px] text-slate-400">Unresolved critical</p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between text-slate-400">
                <span className="text-xs font-medium">Avg Health Score</span>
                <HeartPulse className="h-4 w-4 text-gold-400" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-50">
                {overview.kpis.average_health_score}%
              </p>
              <p className="mt-1 text-[11px] text-slate-400">Composite ML health</p>
            </CardContent>
          </Card>

          <Card>
            <CardContent className="p-4">
              <div className="flex items-center justify-between text-slate-400">
                <span className="text-xs font-medium">Total Energy</span>
                <Zap className="h-4 w-4 text-gold-400" />
              </div>
              <p className="mt-2 text-2xl font-bold text-slate-50">
                {formatNumber(overview.kpis.total_energy_kwh / 1000, 1)} MWh
              </p>
              <p className="mt-1 text-[11px] text-slate-400">
                Intensity: {formatNumber(overview.kpis.energy_intensity_kwh_per_tonne, 1)} kWh/t
              </p>
            </CardContent>
          </Card>

          <Card className="border-l-2 border-l-operational-400/70">
            <CardContent className="p-4">
              <div className="flex items-center justify-between text-slate-400">
                <span className="text-xs font-medium">Production Output</span>
                <Factory className="h-4 w-4 text-operational-400" />
              </div>
              <p className="mt-2 text-2xl font-bold text-limestone">
                {formatNumber(overview.kpis.total_production_tonnes, 0)} t
              </p>
              <p className="mt-1 text-[11px] text-cement">Recorded production</p>
            </CardContent>
          </Card>
        </div>
      )}

      {/* 7 Analytical Charts */}
      {loadingAnalytics || !analytics ? (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-72" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Energy Consumption Over Time (kWh)</CardTitle>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={analytics.energy_over_time}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                    <XAxis dataKey="date" stroke="rgb(var(--chart-label))" fontSize={11} />
                    <YAxis stroke="rgb(var(--chart-label))" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                        borderColor: 'rgb(var(--chart-tooltip-border))',
                        color: 'rgb(var(--limestone))',
                      }}
                    />
                    <Area
                      type="monotone"
                      dataKey="energy_kwh"
                      name="Energy (kWh)"
                      stroke="rgb(var(--gold-500))"
                      fill="rgb(var(--gold-500))"
                      fillOpacity={0.2}
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Production Output vs Target (Tonnes)</CardTitle>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.production_over_time}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                    <XAxis dataKey="date" stroke="rgb(var(--chart-label))" fontSize={11} />
                    <YAxis stroke="rgb(var(--chart-label))" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                        borderColor: 'rgb(var(--chart-tooltip-border))',
                        color: 'rgb(var(--limestone))',
                      }}
                    />
                    <Legend />
                    <Bar
                      dataKey="cement_tonnes"
                      name="Cement Output (t)"
                      fill="rgb(var(--operational))"
                    />
                    <Bar dataKey="target_tonnes" name="Target (t)" fill="rgb(var(--cement))" />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <Card>
              <CardHeader>
                <CardTitle>Equipment Health Distribution</CardTitle>
              </CardHeader>
              <CardContent className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.health_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                    <XAxis dataKey="bucket" stroke="rgb(var(--chart-label))" fontSize={10} />
                    <YAxis allowDecimals={false} stroke="rgb(var(--chart-label))" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                        borderColor: 'rgb(var(--chart-tooltip-border))',
                        color: 'rgb(var(--limestone))',
                      }}
                    />
                    <Bar
                      dataKey="count"
                      name="Assets"
                      fill="rgb(var(--gold-500))"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Failure Risk Distribution</CardTitle>
              </CardHeader>
              <CardContent className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.risk_distribution}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                    <XAxis dataKey="risk_level" stroke="rgb(var(--chart-label))" fontSize={11} />
                    <YAxis allowDecimals={false} stroke="rgb(var(--chart-label))" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                        borderColor: 'rgb(var(--chart-tooltip-border))',
                        color: 'rgb(var(--limestone))',
                      }}
                    />
                    <Bar dataKey="count" name="Equipment" radius={[4, 4, 0, 0]}>
                      {analytics.risk_distribution.map((entry) => (
                        <Cell
                          key={entry.risk_level}
                          fill={RISK_COLORS[entry.risk_level] || 'rgb(var(--chart-label))'}
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Maintenance Work Orders by Status</CardTitle>
              </CardHeader>
              <CardContent className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={analytics.maintenance_history}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                    <XAxis dataKey="status" stroke="rgb(var(--chart-label))" fontSize={11} />
                    <YAxis allowDecimals={false} stroke="rgb(var(--chart-label))" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                        borderColor: 'rgb(var(--chart-tooltip-border))',
                        color: 'rgb(var(--limestone))',
                      }}
                    />
                    <Bar
                      dataKey="count"
                      name="Orders"
                      fill="rgb(var(--chart-cool))"
                      radius={[4, 4, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Temperature Trends (°C)</CardTitle>
              </CardHeader>
              <CardContent className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={analytics.temperature_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                    <XAxis dataKey="timestamp" stroke="rgb(var(--chart-label))" fontSize={10} />
                    <YAxis stroke="rgb(var(--chart-label))" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                        borderColor: 'rgb(var(--chart-tooltip-border))',
                        color: 'rgb(var(--limestone))',
                      }}
                    />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="avg_temperature_c"
                      name="Avg Temp (°C)"
                      stroke="rgb(var(--gold-500))"
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="max_temperature_c"
                      name="Max Temp (°C)"
                      stroke="rgb(var(--critical))"
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Vibration Trends (mm/s)</CardTitle>
              </CardHeader>
              <CardContent className="h-60">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={analytics.vibration_trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                    <XAxis dataKey="timestamp" stroke="rgb(var(--chart-label))" fontSize={10} />
                    <YAxis stroke="rgb(var(--chart-label))" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                        borderColor: 'rgb(var(--chart-tooltip-border))',
                        color: 'rgb(var(--limestone))',
                      }}
                    />
                    <Legend />
                    <Line
                      type="monotone"
                      dataKey="avg_vibration_mms"
                      name="Avg Vibration"
                      stroke="rgb(var(--operational))"
                      dot={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="max_vibration_mms"
                      name="Peak Vibration"
                      stroke="rgb(var(--warning))"
                      dot={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>
        </>
      )}

      {/* High Risk Watchlist & Recent Alerts */}
      {overview && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Highest Failure Risk Equipment</CardTitle>
              <Button variant="ghost" size="sm" onClick={() => navigate('/predictive-maintenance')}>
                View ML Risk
              </Button>
            </CardHeader>
            <CardContent className="divide-y divide-charcoal-700/60 p-0">
              {overview.high_risk_equipment.map((eq) => (
                <button
                  key={eq.id}
                  onClick={() => navigate(`/equipment/${eq.id}`)}
                  className="flex w-full items-center justify-between px-5 py-3 text-left hover:bg-charcoal-800/50 transition-colors"
                >
                  <div>
                    <p className="text-sm font-medium text-slate-100">
                      {eq.id} — {eq.name}
                    </p>
                    <p className="text-xs text-slate-400">
                      {eq.plant_section} • Health {eq.health_score}%
                    </p>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="font-mono text-sm font-semibold text-gold-400">
                      {formatPercent(eq.current_failure_risk)}
                    </span>
                    <Badge status={eq.operating_status} />
                  </div>
                </button>
              ))}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Active Operational Alerts</CardTitle>
              <Button variant="ghost" size="sm" onClick={() => navigate('/alerts')}>
                Manage Alerts
              </Button>
            </CardHeader>
            <CardContent className="divide-y divide-charcoal-700/60 p-0">
              {overview.recent_alerts.length === 0 ? (
                <div className="p-6 text-center text-xs text-slate-400">
                  <Activity className="mx-auto h-6 w-6 text-emerald-400 mb-2" />
                  No unresolved alerts.
                </div>
              ) : (
                overview.recent_alerts.map((al) => (
                  <div key={al.id} className="flex items-center justify-between px-5 py-3">
                    <div className="min-w-0 pr-3">
                      <p className="truncate text-sm font-medium text-slate-100">{al.title}</p>
                      <p className="text-xs text-slate-400">
                        {al.equipment_id} • {al.alert_type} • {formatDateTime(al.triggered_at)}
                      </p>
                    </div>
                    <Badge status={al.severity} />
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
};

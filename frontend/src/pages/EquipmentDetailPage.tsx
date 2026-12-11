import React, { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, BrainCircuit, Wrench } from 'lucide-react';
import {
  CartesianGrid,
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
import { EmptyState, ErrorState } from '@/components/ui/StateDisplay';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import {
  analyticsApi,
  equipmentApi,
  maintenanceApi,
  predictionsApi,
  sensorsApi,
} from '@/services/api';
import type { EquipmentStatus } from '@/types/api';
import { formatDateTime, formatNumber, formatPercent } from '@/utils/formatters';

export const EquipmentDetailPage: React.FC = () => {
  const { id = '' } = useParams();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const { pushToast } = useToast();
  const [selectedStatus, setSelectedStatus] = useState<EquipmentStatus | ''>('');

  const {
    data: eq,
    isLoading,
    error,
  } = useQuery({
    queryKey: ['equipment-detail', id],
    queryFn: () => equipmentApi.get(id),
    enabled: Boolean(id),
  });

  const sensorHistoryQuery = useQuery({
    queryKey: ['equipment-sensors', id],
    queryFn: () => sensorsApi.history(id, { page_size: 40 }),
    enabled: Boolean(id),
  });

  const maintenanceHistoryQuery = useQuery({
    queryKey: ['equipment-maintenance', id],
    queryFn: () => maintenanceApi.history(id, { page_size: 10 }),
    enabled: Boolean(id),
  });
  const sensorHistory = sensorHistoryQuery.data;
  const maintHistory = maintenanceHistoryQuery.data;
  const energyStartDate = new Date(Date.now() - 13 * 86400000).toISOString().slice(0, 10);
  const energyEndDate = new Date().toISOString().slice(0, 10);
  const energyQuery = useQuery({
    queryKey: ['equipment-energy', id, energyStartDate, energyEndDate],
    queryFn: () =>
      analyticsApi.energy({
        equipment_id: id,
        start_date: energyStartDate,
        end_date: energyEndDate,
      }),
    enabled: Boolean(id),
  });

  const statusMutation = useMutation({
    mutationFn: (newStatus: EquipmentStatus) =>
      equipmentApi.update(id, { operating_status: newStatus }),
    onSuccess: (updated) => {
      pushToast(`Status updated to ${updated.operating_status}`, 'success');
      void queryClient.invalidateQueries({ queryKey: ['equipment-detail', id] });
      void queryClient.invalidateQueries({ queryKey: ['equipment-list'] });
    },
    onError: () => {
      setSelectedStatus('');
      pushToast('Failed to update equipment status.', 'error');
    },
  });

  const predictMutation = useMutation({
    mutationFn: () => predictionsApi.predict({ equipment_id: id }),
    onSuccess: (res) => {
      pushToast(
        `ML Risk: ${formatPercent(res.failure_probability)} (${res.risk_level})`,
        res.risk_level === 'CRITICAL' || res.risk_level === 'HIGH' ? 'warning' : 'success',
        res.recommended_action,
      );
      void queryClient.invalidateQueries({ queryKey: ['equipment-detail', id] });
    },
    onError: () => pushToast('Prediction failed.', 'error'),
  });

  if (isLoading) return <Skeleton className="h-96" />;
  if (error || !eq) {
    return <ErrorState message={`Could not load equipment '${id}'.`} />;
  }

  const chartData = [...(sensorHistory?.items ?? [])].reverse().map((r) => ({
    time: new Date(r.recorded_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    temperature_c: r.temperature_c,
    vibration: r.vibration,
    power_kw: r.power_consumption,
  }));
  const equipmentEnergyKwh = energyQuery.data?.equipment_breakdown.find(
    (row) => row.equipment_id === eq.id,
  )?.energy_kwh;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-3">
          <Button variant="ghost" size="sm" onClick={() => navigate('/equipment')}>
            <ArrowLeft className="h-4 w-4" />
            Back
          </Button>
          <div>
            <div className="flex items-center gap-2.5">
              <span className="font-mono text-sm font-semibold text-gold-400">{eq.id}</span>
              <h1 className="text-xl font-bold text-slate-50">{eq.name}</h1>
              <Badge status={eq.operating_status} />
            </div>
            <p className="text-xs text-slate-400">
              {eq.equipment_type} • {eq.plant_section} • Installed {eq.installation_date}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {hasPermission('predictions:run') && (
            <Button
              variant="primary"
              size="sm"
              onClick={() => predictMutation.mutate()}
              disabled={predictMutation.isPending}
            >
              <BrainCircuit className="h-4 w-4" />
              {predictMutation.isPending ? 'Scoring...' : 'Run ML Risk Check'}
            </Button>
          )}
          {hasPermission('equipment:write') && (
            <div className="flex items-center gap-2">
              <Select
                value={selectedStatus || eq.operating_status}
                onChange={(e) => {
                  const val = e.target.value as EquipmentStatus;
                  setSelectedStatus(val);
                  statusMutation.mutate(val);
                }}
                className="w-36 h-8 text-xs"
                aria-label="Update operating status"
              >
                <option value="Operational">Operational</option>
                <option value="Warning">Warning</option>
                <option value="Critical">Critical</option>
                <option value="Maintenance">Maintenance</option>
                <option value="Offline">Offline</option>
              </Select>
            </div>
          )}
        </div>
      </div>

      {/* Telemetry Summary Cards */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-8">
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-400">Health Score</p>
            <p className="mt-1 text-xl font-bold text-slate-50">{eq.health_score}%</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-400">Failure Risk</p>
            <p className="mt-1 text-xl font-bold text-gold-400">
              {formatPercent(eq.current_failure_risk)}
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-400">Temperature</p>
            <p className="mt-1 text-xl font-bold text-slate-50">
              {formatNumber(eq.temperature)} °C
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-400">Vibration</p>
            <p className="mt-1 text-xl font-bold text-slate-50">
              {formatNumber(eq.vibration, 2)} mm/s
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-400">Rotational Speed</p>
            <p className="mt-1 text-xl font-bold text-slate-50">{formatNumber(eq.rpm, 0)} RPM</p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-400">Power Draw</p>
            <p className="mt-1 text-xl font-bold text-slate-50">
              {formatNumber(eq.power_consumption, 0)} kW
            </p>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-400">Energy Consumption (14 days)</p>
            <p className="mt-1 text-xl font-bold text-slate-50">
              {energyQuery.isError
                ? 'Unavailable'
                : energyQuery.isLoading
                  ? 'Loading...'
                  : equipmentEnergyKwh === undefined
                    ? '—'
                    : `${formatNumber(equipmentEnergyKwh, 0)} kWh`}
            </p>
            {energyQuery.isError && (
              <button
                type="button"
                onClick={() => void energyQuery.refetch()}
                className="mt-1 text-[11px] text-critical-400 underline"
              >
                Retry
              </button>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardContent className="p-4">
            <p className="text-xs text-slate-400">Operating Hours</p>
            <p className="mt-1 text-xl font-bold text-slate-50">
              {formatNumber(eq.operating_hours, 0)} h
            </p>
          </CardContent>
        </Card>
      </div>

      {/* Historical Performance Charts */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Historical Temperature &amp; Power Trend</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            {sensorHistoryQuery.isError ? (
              <ErrorState
                message={`Could not load sensor history for ${eq.id}.`}
                onRetry={() => void sensorHistoryQuery.refetch()}
              />
            ) : sensorHistoryQuery.isLoading ? (
              <Skeleton className="h-full" />
            ) : chartData.length === 0 ? (
              <EmptyState
                title="No sensor history available"
                description={`No telemetry has been recorded for ${eq.id}.`}
              />
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={chartData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                  <XAxis dataKey="time" stroke="rgb(var(--chart-label))" fontSize={10} />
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
                    dataKey="temperature_c"
                    name="Temp (°C)"
                    stroke="rgb(var(--critical))"
                    dot={false}
                  />
                  <Line
                    type="monotone"
                    dataKey="power_kw"
                    name="Power (kW)"
                    stroke="rgb(var(--gold-500))"
                    dot={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Historical Vibration Profile (mm/s)</CardTitle>
          </CardHeader>
          <CardContent className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                <XAxis dataKey="time" stroke="rgb(var(--chart-label))" fontSize={10} />
                <YAxis stroke="rgb(var(--chart-label))" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                    borderColor: 'rgb(var(--chart-tooltip-border))',
                    color: 'rgb(var(--limestone))',
                  }}
                />
                <Line
                  type="monotone"
                  dataKey="vibration"
                  name="Vibration (mm/s)"
                  stroke="rgb(var(--operational))"
                  dot={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </CardContent>
        </Card>
      </div>

      {/* Maintenance History */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Wrench className="h-4 w-4 text-gold-400" />
            Equipment Maintenance History
          </CardTitle>
          <span className="text-xs text-slate-400">
            Last: {eq.last_maintenance_date ?? '—'} • Next: {eq.next_maintenance_date ?? '—'}
          </span>
        </CardHeader>
        <CardContent className="p-0">
          {maintenanceHistoryQuery.isError ? (
            <ErrorState
              message={`Could not load maintenance history for ${eq.id}.`}
              onRetry={() => void maintenanceHistoryQuery.refetch()}
            />
          ) : maintenanceHistoryQuery.isLoading ? (
            <Skeleton className="m-4 h-24" />
          ) : !maintHistory || maintHistory.items.length === 0 ? (
            <p className="p-6 text-center text-xs text-slate-400">
              No maintenance orders recorded for {eq.id}.
            </p>
          ) : (
            <div className="divide-y divide-charcoal-700/60">
              {maintHistory.items.map((wo) => (
                <div key={wo.id} className="flex items-center justify-between px-5 py-3">
                  <div>
                    <p className="text-sm font-medium text-slate-100">
                      <span className="font-mono text-xs text-gold-400 mr-2">{wo.order_code}</span>
                      {wo.title}
                    </p>
                    <p className="text-xs text-slate-400">
                      Assigned: {wo.assigned_to} • Priority: {wo.priority} • Updated:{' '}
                      {formatDateTime(wo.updated_at)}
                    </p>
                  </div>
                  <Badge status={wo.status} />
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
};

import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Activity, Play, Radio, Square } from 'lucide-react';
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
import { Input, Select } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState, ErrorState } from '@/components/ui/StateDisplay';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { useWebSocket } from '@/hooks/useWebSocket';
import { sensorsApi, simulatorApi } from '@/services/api';
import { formatDateTime, formatNumber } from '@/utils/formatters';

export const SensorMonitoringPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const { pushToast } = useToast();
  const [selectedEq, setSelectedEq] = useState('EQ-001');
  const [intervalSec, setIntervalSec] = useState('5');

  const simulatorQuery = useQuery({
    queryKey: ['simulator-status'],
    queryFn: () => simulatorApi.status(),
    refetchInterval: 10000,
  });

  const latestQuery = useQuery({
    queryKey: ['sensors-latest'],
    queryFn: () => sensorsApi.latest(),
  });

  const historyQuery = useQuery({
    queryKey: ['sensor-history', selectedEq],
    queryFn: () => sensorsApi.history(selectedEq, { page_size: 40 }),
  });
  const simStatus = simulatorQuery.data;
  const latestSensors = latestQuery.data;
  const historyData = historyQuery.data;

  const { connected: wsConnected } = useWebSocket({
    path: '/ws/sensors',
    onMessage: (msg: { type?: string }) => {
      if (msg.type === 'sensor_batch' || msg.type === 'sensor_reading') {
        void latestQuery.refetch();
        void historyQuery.refetch();
        void simulatorQuery.refetch();
      }
    },
  });

  const startMutation = useMutation({
    mutationFn: () => simulatorApi.start(Number(intervalSec) || 5),
    onSuccess: () => {
      pushToast('Simulated telemetry stream started.', 'success');
      void queryClient.invalidateQueries({ queryKey: ['simulator-status'] });
    },
    onError: () => pushToast('Could not start simulator.', 'error'),
  });

  const stopMutation = useMutation({
    mutationFn: () => simulatorApi.stop(),
    onSuccess: () => {
      pushToast('Simulated telemetry stream stopped.', 'info');
      void queryClient.invalidateQueries({ queryKey: ['simulator-status'] });
    },
    onError: () => pushToast('Could not stop simulator.', 'error'),
  });

  const trendData = [...(historyData?.items ?? [])].reverse().map((r) => ({
    time: new Date(r.recorded_at).toLocaleTimeString([], {
      hour: '2-digit',
      minute: '2-digit',
      second: '2-digit',
    }),
    temperature_c: r.temperature_c,
    vibration: r.vibration,
    power_kw: r.power_consumption,
  }));

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-50">
            Real-Time Sensor Monitoring &amp; Anomaly Detection
          </h1>
          <p className="text-xs text-slate-400">
            Isolation Forest anomaly scoring on simulated equipment telemetry • WebSocket:{' '}
            <span className={wsConnected ? 'text-emerald-400' : 'text-amber-400'}>
              {wsConnected ? 'Connected (/ws/sensors)' : 'Disconnected'}
            </span>
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 rounded-xl border border-charcoal-700 bg-charcoal-850 px-3 py-2">
          <Radio
            className={`h-4 w-4 ${simStatus?.running ? 'text-emerald-400 animate-pulse' : 'text-slate-500'}`}
          />
          <span className="text-xs font-medium text-slate-200">
            Simulator:{' '}
            {simulatorQuery.isError ? 'UNAVAILABLE' : simStatus?.running ? 'RUNNING' : 'STOPPED'}{' '}
            (Ticks: {simStatus?.ticks_completed ?? '—'})
          </span>
          {simulatorQuery.isError && (
            <button
              type="button"
              onClick={() => void simulatorQuery.refetch()}
              className="text-xs text-critical-400 underline"
            >
              Retry
            </button>
          )}
          <Input
            type="number"
            min={1}
            max={60}
            value={intervalSec}
            onChange={(e) => setIntervalSec(e.target.value)}
            className="w-16 h-8 text-xs"
            aria-label="Simulation interval seconds"
          />
          <span className="text-xs text-slate-400">sec</span>
          {hasPermission('simulator:control') && (
            <>
              <Button
                size="sm"
                onClick={() => startMutation.mutate()}
                disabled={!simStatus || simStatus.running || startMutation.isPending}
              >
                <Play className="h-3.5 w-3.5" />
                Start
              </Button>
              <Button
                variant="danger"
                size="sm"
                onClick={() => stopMutation.mutate()}
                disabled={!simStatus?.running || stopMutation.isPending}
              >
                <Square className="h-3.5 w-3.5" />
                Stop
              </Button>
            </>
          )}
        </div>
      </div>

      {/* Latest Readings Grid */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-gold-400" />
            Latest Simulated Equipment Telemetry
          </CardTitle>
        </CardHeader>
        {latestQuery.isError ? (
          <div className="p-4">
            <ErrorState
              message="Failed to load the latest sensor readings."
              onRetry={() => void latestQuery.refetch()}
            />
          </div>
        ) : latestQuery.isLoading ? (
          <div className="p-4">
            <Skeleton className="h-56" />
          </div>
        ) : !latestSensors?.length ? (
          <div className="p-4">
            <EmptyState
              title="No sensor readings available"
              description="No telemetry has been recorded for the current equipment set."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-charcoal-700 text-slate-400 uppercase">
                <tr>
                  <th className="px-4 py-3">Equipment</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Temp (°C)</th>
                  <th className="px-4 py-3">Vibration</th>
                  <th className="px-4 py-3">RPM</th>
                  <th className="px-4 py-3">Torque</th>
                  <th className="px-4 py-3">Power (kW)</th>
                  <th className="px-4 py-3">Anomaly</th>
                  <th className="px-4 py-3">Updated</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-charcoal-700/60">
                {latestSensors?.map((item) => {
                  const r = item.latest_reading;
                  return (
                    <tr
                      key={item.equipment_id}
                      onClick={() => setSelectedEq(item.equipment_id)}
                      className={`cursor-pointer hover:bg-charcoal-800/50 ${
                        selectedEq === item.equipment_id ? 'bg-gold-500/5' : ''
                      }`}
                    >
                      <td className="px-4 py-2.5 font-medium text-slate-100">
                        <span className="font-mono text-gold-400 mr-2">{item.equipment_id}</span>
                        {item.equipment_name}
                      </td>
                      <td className="px-4 py-2.5">
                        <Badge status={item.operating_status} />
                      </td>
                      <td className="px-4 py-2.5 font-mono">
                        {r ? formatNumber(r.temperature_c, 1) : '—'}
                      </td>
                      <td className="px-4 py-2.5 font-mono">
                        {r ? `${formatNumber(r.vibration, 2)} mm/s` : '—'}
                      </td>
                      <td className="px-4 py-2.5 font-mono">{r ? formatNumber(r.rpm, 0) : '—'}</td>
                      <td className="px-4 py-2.5 font-mono">
                        {r ? formatNumber(r.torque, 1) : '—'}
                      </td>
                      <td className="px-4 py-2.5 font-mono">
                        {r ? formatNumber(r.power_consumption, 1) : '—'}
                      </td>
                      <td className="px-4 py-2.5">
                        {r?.is_anomaly ? (
                          <Badge status="CRITICAL">Anomaly</Badge>
                        ) : (
                          <Badge status="Operational">Normal</Badge>
                        )}
                      </td>
                      <td className="px-4 py-2.5 text-slate-400">
                        {r ? formatDateTime(r.recorded_at) : '—'}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      {/* Equipment Trend Chart */}
      <Card>
        <CardHeader>
          <CardTitle>Equipment Sensor Trend — {selectedEq}</CardTitle>
          <Select
            value={selectedEq}
            onChange={(e) => setSelectedEq(e.target.value)}
            className="w-60 h-8 text-xs"
            aria-label="Select equipment for trend chart"
          >
            {latestSensors?.map((s) => (
              <option key={s.equipment_id} value={s.equipment_id}>
                {s.equipment_id} — {s.equipment_name}
              </option>
            ))}
          </Select>
        </CardHeader>
        <CardContent className="h-72">
          {historyQuery.isError ? (
            <ErrorState
              message={`Failed to load sensor history for ${selectedEq}.`}
              onRetry={() => void historyQuery.refetch()}
            />
          ) : historyQuery.isLoading ? (
            <Skeleton className="h-full" />
          ) : trendData.length === 0 ? (
            <EmptyState
              title="No sensor history available"
              description={`No readings have been recorded for ${selectedEq}.`}
            />
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trendData}>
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
                  dataKey="vibration"
                  name="Vibration (mm/s)"
                  stroke="rgb(var(--operational))"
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
    </div>
  );
};

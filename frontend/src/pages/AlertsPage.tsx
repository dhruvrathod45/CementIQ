import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertTriangle, Check, CheckCheck } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState, ErrorState } from '@/components/ui/StateDisplay';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { useWebSocket } from '@/hooks/useWebSocket';
import { alertsApi } from '@/services/api';
import { formatDateTime } from '@/utils/formatters';

export const AlertsPage: React.FC = () => {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const { pushToast } = useToast();
  const [severity, setSeverity] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [search, setSearch] = useState('');

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['alerts-list', severity, statusFilter],
    queryFn: () =>
      alertsApi.list({
        severity: severity || undefined,
        status: statusFilter || undefined,
        page_size: 50,
      }),
  });
  const filteredAlerts = (data?.items ?? []).filter((alert) =>
    [alert.equipment_id, alert.alert_type, alert.title, alert.description]
      .join(' ')
      .toLowerCase()
      .includes(search.trim().toLowerCase()),
  );

  useWebSocket({
    path: '/ws/alerts',
    onMessage: (msg: { type?: string; alert?: { title?: string } }) => {
      if (msg.type === 'alert_created') {
        pushToast('New Operational Alert', 'warning', msg.alert?.title);
      }
      void queryClient.invalidateQueries({ queryKey: ['alerts-list'] });
      void queryClient.invalidateQueries({ queryKey: ['alerts-badge'] });
    },
  });

  const ackMutation = useMutation({
    mutationFn: (id: number) => alertsApi.acknowledge(id),
    onSuccess: () => {
      pushToast('Alert acknowledged.', 'info');
      void queryClient.invalidateQueries({ queryKey: ['alerts-list'] });
      void queryClient.invalidateQueries({ queryKey: ['alerts-badge'] });
    },
    onError: () => pushToast('Failed to acknowledge alert.', 'error'),
  });

  const resolveMutation = useMutation({
    mutationFn: (id: number) =>
      alertsApi.resolve(id, 'Resolved via CementIQ Alert Console after inspection.'),
    onSuccess: () => {
      pushToast('Alert marked as resolved.', 'success');
      void queryClient.invalidateQueries({ queryKey: ['alerts-list'] });
      void queryClient.invalidateQueries({ queryKey: ['alerts-badge'] });
    },
    onError: () => pushToast('Failed to resolve alert.', 'error'),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Alert &amp; Notification Center</h1>
          <p className="text-xs text-slate-400">
            Persistent PostgreSQL alert store with live WebSocket notifications (/ws/alerts)
          </p>
        </div>
        <div className="flex flex-wrap gap-2.5">
          <Input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search alerts..."
            aria-label="Search alerts"
            className="w-48"
          />
          <Select value={severity} onChange={(e) => setSeverity(e.target.value)} className="w-40">
            <option value="">All Severities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="WARNING">WARNING</option>
            <option value="INFO">INFO</option>
          </Select>
          <Select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="w-44"
          >
            <option value="">All Statuses</option>
            <option value="OPEN">OPEN</option>
            <option value="ACKNOWLEDGED">ACKNOWLEDGED</option>
            <option value="RESOLVED">RESOLVED</option>
          </Select>
        </div>
      </div>

      {isLoading ? (
        <Skeleton className="h-72" />
      ) : error ? (
        <ErrorState message="Failed to load alerts from the API." onRetry={() => void refetch()} />
      ) : filteredAlerts.length === 0 ? (
        <EmptyState
          title="No alerts match the selected filters"
          description="Try a different search or filter, or confirm that there are active alerts."
        />
      ) : (
        <Card>
          <div className="divide-y divide-charcoal-700/60">
            {filteredAlerts.map((alert) => (
              <div
                key={alert.id}
                className="flex flex-col gap-3 px-5 py-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-amber-400" />
                    <span className="font-mono text-xs text-gold-400">{alert.equipment_id}</span>
                    <span className="text-sm font-semibold text-slate-100">{alert.title}</span>
                    <Badge status={alert.severity} />
                    <Badge status={alert.status} />
                  </div>
                  <p className="text-xs text-slate-300">{alert.description}</p>
                  <p className="text-[11px] text-slate-400">
                    Type: {alert.alert_type} • Triggered: {formatDateTime(alert.triggered_at)}
                    {alert.acknowledged_by ? ` • Ack by ${alert.acknowledged_by}` : ''}
                    {alert.resolved_by ? ` • Resolved by ${alert.resolved_by}` : ''}
                  </p>
                </div>

                {hasPermission('alerts:manage') && alert.status !== 'RESOLVED' && (
                  <div className="flex items-center gap-2 shrink-0">
                    {alert.status === 'OPEN' && (
                      <Button
                        variant="secondary"
                        size="sm"
                        onClick={() => ackMutation.mutate(alert.id)}
                        disabled={ackMutation.isPending}
                      >
                        <Check className="h-3.5 w-3.5" />
                        Acknowledge
                      </Button>
                    )}
                    <Button
                      variant="primary"
                      size="sm"
                      onClick={() => resolveMutation.mutate(alert.id)}
                      disabled={resolveMutation.isPending}
                    >
                      <CheckCheck className="h-3.5 w-3.5" />
                      Resolve
                    </Button>
                  </div>
                )}
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
};

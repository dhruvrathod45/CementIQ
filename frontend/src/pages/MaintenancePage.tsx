import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Plus, Search, Wrench } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState, ErrorState } from '@/components/ui/StateDisplay';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { equipmentApi, maintenanceApi } from '@/services/api';
import type { MaintenanceOrder } from '@/types/api';
import { formatDateTime } from '@/utils/formatters';

const maintenanceSchema = z.object({
  equipment_id: z.string().min(3),
  title: z.string().min(3, 'Title must be at least 3 characters'),
  description: z.string().min(3, 'Description is required'),
  priority: z.enum(['Low', 'Medium', 'High', 'Critical']),
  status: z.enum(['Open', 'Scheduled', 'In Progress', 'Completed', 'Cancelled']),
  assigned_to: z.string().min(2, 'Assignee is required'),
  scheduled_date: z.string().optional(),
  notes: z.string().optional(),
});

type MaintenanceFormValues = z.infer<typeof maintenanceSchema>;

export const MaintenancePage: React.FC = () => {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const { pushToast } = useToast();

  const [statusFilter, setStatusFilter] = useState('');
  const [priorityFilter, setPriorityFilter] = useState('');
  const [search, setSearch] = useState('');
  const [showCreate, setShowCreate] = useState(false);

  const equipmentListQuery = useQuery({
    queryKey: ['maint-equipment-list'],
    queryFn: () => equipmentApi.list({ page_size: 50 }),
  });

  const ordersQuery = useQuery({
    queryKey: ['maintenance-orders', statusFilter, priorityFilter],
    queryFn: () =>
      maintenanceApi.list({
        status: statusFilter || undefined,
        priority: priorityFilter || undefined,
        page_size: 50,
      }),
  });
  const filteredOrders = (ordersQuery.data?.items ?? []).filter((order) =>
    [order.order_code, order.equipment_id, order.title, order.description, order.assigned_to]
      .join(' ')
      .toLowerCase()
      .includes(search.trim().toLowerCase()),
  );

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors },
  } = useForm<MaintenanceFormValues>({
    resolver: zodResolver(maintenanceSchema),
    defaultValues: {
      equipment_id: 'EQ-001',
      priority: 'High',
      status: 'Open',
      assigned_to: 'Rohan Mehta',
    },
  });

  const createMutation = useMutation({
    mutationFn: (values: MaintenanceFormValues) =>
      maintenanceApi.create({
        ...values,
        scheduled_date: values.scheduled_date
          ? new Date(values.scheduled_date).toISOString()
          : null,
      }),
    onSuccess: (wo) => {
      pushToast(`Created work order ${wo.order_code}`, 'success');
      setShowCreate(false);
      reset();
      void queryClient.invalidateQueries({ queryKey: ['maintenance-orders'] });
    },
    onError: () => pushToast('Failed to create work order.', 'error'),
  });

  const updateStatusMutation = useMutation({
    mutationFn: ({ id, status }: { id: number; status: MaintenanceOrder['status'] }) =>
      maintenanceApi.update(id, { status }),
    onSuccess: (wo) => {
      pushToast(`${wo.order_code} marked ${wo.status}`, 'success');
      void queryClient.invalidateQueries({ queryKey: ['maintenance-orders'] });
      void queryClient.invalidateQueries({ queryKey: ['equipment-list'] });
    },
    onError: () => pushToast('Could not update work order.', 'error'),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Maintenance Work Order Management</h1>
          <p className="text-xs text-slate-400">
            Schedule preventive inspections, track repairs, and log completed maintenance history
          </p>
        </div>
        {hasPermission('maintenance:write') && (
          <Button onClick={() => setShowCreate((v) => !v)}>
            <Plus className="h-4 w-4" />
            {showCreate ? 'Close Form' : 'New Work Order'}
          </Button>
        )}
      </div>

      {showCreate && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Wrench className="h-4 w-4 text-gold-400" />
              Create Maintenance Work Order
            </CardTitle>
          </CardHeader>
          <CardContent>
            {equipmentListQuery.isError && (
              <ErrorState
                message="Could not load equipment choices for this work order."
                onRetry={() => void equipmentListQuery.refetch()}
              />
            )}
            <form
              onSubmit={handleSubmit((vals) => createMutation.mutate(vals))}
              className="grid grid-cols-1 gap-4 sm:grid-cols-3"
            >
              <div>
                <label className="text-xs text-slate-400">Equipment</label>
                <Select {...register('equipment_id')}>
                  {equipmentListQuery.data?.items.map((eq) => (
                    <option key={eq.id} value={eq.id}>
                      {eq.id} — {eq.name}
                    </option>
                  ))}
                </Select>
              </div>
              <div className="sm:col-span-2">
                <label className="text-xs text-slate-400">Work Order Title</label>
                <Input placeholder="Replace Kiln Drive Gearbox Seal" {...register('title')} />
                {errors.title && (
                  <p className="text-xs text-red-400 mt-1">{errors.title.message}</p>
                )}
              </div>
              <div className="sm:col-span-3">
                <label className="text-xs text-slate-400">Description</label>
                <Input
                  placeholder="Inspection scope and safety isolation notes..."
                  {...register('description')}
                />
                {errors.description && (
                  <p className="text-xs text-red-400 mt-1">{errors.description.message}</p>
                )}
              </div>
              <div>
                <label className="text-xs text-slate-400">Priority</label>
                <Select {...register('priority')}>
                  <option value="Low">Low</option>
                  <option value="Medium">Medium</option>
                  <option value="High">High</option>
                  <option value="Critical">Critical</option>
                </Select>
              </div>
              <div>
                <label className="text-xs text-slate-400">Initial Status</label>
                <Select {...register('status')}>
                  <option value="Open">Open</option>
                  <option value="Scheduled">Scheduled</option>
                  <option value="In Progress">In Progress</option>
                </Select>
              </div>
              <div>
                <label className="text-xs text-slate-400">Assigned Engineer</label>
                <Input {...register('assigned_to')} />
                {errors.assigned_to && (
                  <p className="text-xs text-red-400 mt-1">{errors.assigned_to.message}</p>
                )}
              </div>
              <div>
                <label className="text-xs text-slate-400">Scheduled Date</label>
                <Input type="datetime-local" {...register('scheduled_date')} />
              </div>
              <div className="sm:col-span-2">
                <label className="text-xs text-slate-400">Maintenance Notes</label>
                <Input placeholder="Optional spare parts or LOTO notes" {...register('notes')} />
              </div>
              <div className="sm:col-span-3">
                <Button
                  type="submit"
                  disabled={createMutation.isPending || equipmentListQuery.isError}
                >
                  {createMutation.isPending ? 'Creating...' : 'Create Work Order'}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      <div className="flex flex-wrap gap-3">
        <div className="relative min-w-[220px] flex-1">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
          <Input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search work orders..."
            aria-label="Search work orders"
            className="pl-9"
          />
        </div>
        <Select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="w-44"
        >
          <option value="">All Statuses</option>
          <option value="Open">Open</option>
          <option value="Scheduled">Scheduled</option>
          <option value="In Progress">In Progress</option>
          <option value="Completed">Completed</option>
          <option value="Cancelled">Cancelled</option>
        </Select>
        <Select
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="w-44"
        >
          <option value="">All Priorities</option>
          <option value="Low">Low</option>
          <option value="Medium">Medium</option>
          <option value="High">High</option>
          <option value="Critical">Critical</option>
        </Select>
      </div>

      {ordersQuery.isLoading ? (
        <Skeleton className="h-64" />
      ) : ordersQuery.isError ? (
        <ErrorState
          message="Failed to load maintenance work orders."
          onRetry={() => void ordersQuery.refetch()}
        />
      ) : filteredOrders.length === 0 ? (
        <EmptyState
          title="No maintenance orders found"
          description="Create a new maintenance work order or clear active filters."
        />
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-charcoal-700 text-slate-400 uppercase">
                <tr>
                  <th className="px-4 py-3">Order</th>
                  <th className="px-4 py-3">Equipment</th>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Priority</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Assigned To</th>
                  <th className="px-4 py-3">Scheduled</th>
                  {hasPermission('maintenance:write') && (
                    <th className="px-4 py-3">Update Status</th>
                  )}
                </tr>
              </thead>
              <tbody className="divide-y divide-charcoal-700/60">
                {filteredOrders.map((wo) => (
                  <tr key={wo.id}>
                    <td className="px-4 py-3 font-mono text-gold-400">{wo.order_code}</td>
                    <td className="px-4 py-3 font-mono">{wo.equipment_id}</td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-slate-100">{wo.title}</p>
                      <p className="text-[11px] text-slate-400">{wo.description}</p>
                    </td>
                    <td className="px-4 py-3">
                      <Badge
                        status={
                          wo.priority === 'Critical'
                            ? 'CRITICAL'
                            : wo.priority === 'High'
                              ? 'Warning'
                              : 'Operational'
                        }
                      >
                        {wo.priority}
                      </Badge>
                    </td>
                    <td className="px-4 py-3">
                      <Badge status={wo.status} />
                    </td>
                    <td className="px-4 py-3 text-slate-300">{wo.assigned_to}</td>
                    <td className="px-4 py-3 text-slate-400">
                      {formatDateTime(wo.scheduled_date)}
                    </td>
                    {hasPermission('maintenance:write') && (
                      <td className="px-4 py-3">
                        <Select
                          value={wo.status}
                          onChange={(e) =>
                            updateStatusMutation.mutate({
                              id: wo.id,
                              status: e.target.value as MaintenanceOrder['status'],
                            })
                          }
                          className="h-7 w-32 text-xs"
                          aria-label={`Update status for ${wo.order_code}`}
                        >
                          <option value="Open">Open</option>
                          <option value="Scheduled">Scheduled</option>
                          <option value="In Progress">In Progress</option>
                          <option value="Completed">Completed</option>
                          <option value="Cancelled">Cancelled</option>
                        </Select>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}
    </div>
  );
};

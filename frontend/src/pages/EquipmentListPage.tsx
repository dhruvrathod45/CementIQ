import React, { useEffect, useState } from 'react';
import { useNavigate, useSearchParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Search } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState, ErrorState } from '@/components/ui/StateDisplay';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { equipmentApi } from '@/services/api';
import type { EquipmentStatus } from '@/types/api';
import { formatNumber, formatPercent } from '@/utils/formatters';

const EQUIPMENT_TYPES = [
  'Rotary Kiln',
  'Cement Ball Mill',
  'Raw Mill',
  'Clinker Cooler',
  'Conveyor Belt',
  'Industrial Motors',
  'Separator',
  'Grinding System',
];

export const EquipmentListPage: React.FC = () => {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const { pushToast } = useToast();

  const [search, setSearch] = useState(searchParams.get('search') || '');
  const [statusFilter, setStatusFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [showAddForm, setShowAddForm] = useState(false);

  const [newEq, setNewEq] = useState({
    id: 'EQ-009',
    name: '',
    equipment_type: 'Industrial Motors',
    plant_section: 'Pyroprocessing',
    operating_status: 'Operational' as EquipmentStatus,
    installation_date: '2024-01-15',
  });

  useEffect(() => {
    const paramSearch = searchParams.get('search');
    if (paramSearch !== null) setSearch(paramSearch);
  }, [searchParams]);

  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['equipment-list', search, statusFilter, typeFilter],
    queryFn: () =>
      equipmentApi.list({
        search: search || undefined,
        operating_status: statusFilter || undefined,
        equipment_type: typeFilter || undefined,
        page_size: 50,
      }),
  });

  const createMutation = useMutation({
    mutationFn: () => equipmentApi.create(newEq),
    onSuccess: (created) => {
      pushToast(`Added ${created.id} — ${created.name}`, 'success');
      setShowAddForm(false);
      void queryClient.invalidateQueries({ queryKey: ['equipment-list'] });
    },
    onError: (err: unknown) => {
      const msg =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Could not create equipment.';
      pushToast(msg, 'error');
    },
  });

  if (error) {
    return <ErrorState message="Failed to load equipment inventory." onRetry={() => void refetch()} />;
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Industrial Equipment Inventory</h1>
          <p className="text-xs text-slate-400">
            Monitor health scores, operating telemetry, and failure risk across plant assets
          </p>
        </div>
        {hasPermission('equipment:write') && (
          <Button onClick={() => setShowAddForm((v) => !v)}>
            <Plus className="h-4 w-4" />
            {showAddForm ? 'Close Form' : 'Add Equipment'}
          </Button>
        )}
      </div>

      {showAddForm && (
        <Card>
          <CardHeader>
            <CardTitle>Register New Plant Equipment</CardTitle>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                createMutation.mutate();
              }}
              className="grid grid-cols-1 gap-4 sm:grid-cols-3"
            >
              <div>
                <label className="text-xs text-slate-400">Equipment ID (e.g. EQ-009)</label>
                <Input
                  value={newEq.id}
                  onChange={(e) => setNewEq({ ...newEq, id: e.target.value })}
                  required
                />
              </div>
              <div>
                <label className="text-xs text-slate-400">Equipment Name</label>
                <Input
                  value={newEq.name}
                  onChange={(e) => setNewEq({ ...newEq, name: e.target.value })}
                  placeholder="Auxiliary Kiln Fan Motor"
                  required
                />
              </div>
              <div>
                <label className="text-xs text-slate-400">Equipment Type</label>
                <Select
                  value={newEq.equipment_type}
                  onChange={(e) => setNewEq({ ...newEq, equipment_type: e.target.value })}
                >
                  {EQUIPMENT_TYPES.map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </Select>
              </div>
              <div>
                <label className="text-xs text-slate-400">Plant Section</label>
                <Input
                  value={newEq.plant_section}
                  onChange={(e) => setNewEq({ ...newEq, plant_section: e.target.value })}
                  required
                />
              </div>
              <div>
                <label className="text-xs text-slate-400">Installation Date</label>
                <Input
                  type="date"
                  value={newEq.installation_date}
                  onChange={(e) => setNewEq({ ...newEq, installation_date: e.target.value })}
                  required
                />
              </div>
              <div className="flex items-end">
                <Button type="submit" disabled={createMutation.isPending} className="w-full">
                  {createMutation.isPending ? 'Saving...' : 'Create Equipment'}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      )}

      {/* Search & Filters */}
      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="h-4 w-4 text-slate-500 absolute left-3 top-2.5" />
          <Input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by ID, name, or plant section..."
            className="pl-9"
          />
        </div>
        <Select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="w-48"
        >
          <option value="">All Equipment Types</option>
          {EQUIPMENT_TYPES.map((t) => (
            <option key={t} value={t}>
              {t}
            </option>
          ))}
        </Select>
        <Select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="w-44"
        >
          <option value="">All Statuses</option>
          <option value="Operational">Operational</option>
          <option value="Warning">Warning</option>
          <option value="Critical">Critical</option>
          <option value="Maintenance">Maintenance</option>
          <option value="Offline">Offline</option>
        </Select>
      </div>

      {isLoading ? (
        <Skeleton className="h-80" />
      ) : !data || data.items.length === 0 ? (
        <EmptyState
          title="No equipment matched your filters"
          description="Try clearing the search query or status filter."
        />
      ) : (
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-charcoal-700 bg-charcoal-900/70 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Equipment Name</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Section</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Health</th>
                  <th className="px-4 py-3">Failure Risk</th>
                  <th className="px-4 py-3">Temp (°C)</th>
                  <th className="px-4 py-3">Vibration</th>
                  <th className="px-4 py-3">Power (kW)</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-charcoal-700/60">
                {data.items.map((eq) => (
                  <tr
                    key={eq.id}
                    onClick={() => navigate(`/equipment/${eq.id}`)}
                    className="cursor-pointer hover:bg-charcoal-800/50 transition-colors"
                  >
                    <td className="px-4 py-3 font-mono text-xs text-gold-400">{eq.id}</td>
                    <td className="px-4 py-3 font-medium text-slate-100">{eq.name}</td>
                    <td className="px-4 py-3 text-slate-300">{eq.equipment_type}</td>
                    <td className="px-4 py-3 text-slate-400">{eq.plant_section}</td>
                    <td className="px-4 py-3">
                      <Badge status={eq.operating_status} />
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-200">{eq.health_score}%</td>
                    <td className="px-4 py-3 font-mono font-semibold text-gold-400">
                      {formatPercent(eq.current_failure_risk)}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-300">
                      {formatNumber(eq.temperature, 1)}
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-300">
                      {formatNumber(eq.vibration, 2)} mm/s
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-300">
                      {formatNumber(eq.power_consumption, 0)}
                    </td>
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

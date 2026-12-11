import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Download, Zap } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Select } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { ErrorState } from '@/components/ui/StateDisplay';
import { useToast } from '@/context/ToastContext';
import { analyticsApi } from '@/services/api';
import { formatNumber } from '@/utils/formatters';

export const EnergyProductionPage: React.FC = () => {
  const { pushToast } = useToast();
  const [granularity, setGranularity] = useState<'daily' | 'weekly' | 'monthly'>('daily');
  const [daysWindow, setDaysWindow] = useState('14');
  const [downloadingReport, setDownloadingReport] = useState<string | null>(null);

  const endDate = new Date().toISOString().slice(0, 10);
  const startDate = new Date(Date.now() - Number(daysWindow) * 86400000).toISOString().slice(0, 10);

  const energyQuery = useQuery({
    queryKey: ['analytics-energy', startDate, endDate],
    queryFn: () => analyticsApi.energy({ start_date: startDate, end_date: endDate }),
  });

  const productionQuery = useQuery({
    queryKey: ['analytics-production', startDate, endDate],
    queryFn: () => analyticsApi.production({ start_date: startDate, end_date: endDate }),
  });

  const efficiencyQuery = useQuery({
    queryKey: ['analytics-efficiency', startDate, endDate],
    queryFn: () => analyticsApi.efficiency({ start_date: startDate, end_date: endDate }),
  });
  const energyData = energyQuery.data;
  const prodData = productionQuery.data;
  const effData = efficiencyQuery.data;

  const handleDownload = async (reportType: 'energy' | 'production') => {
    setDownloadingReport(reportType);
    try {
      await analyticsApi.downloadReport(reportType, { start_date: startDate, end_date: endDate });
      pushToast(`Downloaded ${reportType} CSV report.`, 'success');
    } catch {
      pushToast(`Failed to download ${reportType} report.`, 'error');
    } finally {
      setDownloadingReport(null);
    }
  };

  const prodSeries =
    granularity === 'weekly'
      ? (prodData?.weekly_production ?? [])
      : granularity === 'monthly'
        ? (prodData?.monthly_production ?? [])
        : (prodData?.daily_production ?? []);

  const prodKey = granularity === 'weekly' ? 'week' : granularity === 'monthly' ? 'month' : 'date';

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-50">Energy &amp; Production Analytics</h1>
          <p className="text-xs text-slate-400">
            Energy Intensity = Total Energy Consumed (kWh) / Production Output (tonnes)
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Select
            value={daysWindow}
            onChange={(e) => setDaysWindow(e.target.value)}
            className="w-36"
          >
            <option value="7">Last 7 days</option>
            <option value="14">Last 14 days</option>
            <option value="30">Last 30 days</option>
          </Select>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void handleDownload('energy')}
            disabled={downloadingReport !== null}
          >
            <Download className="h-4 w-4" />
            {downloadingReport === 'energy' ? 'Exporting...' : 'Energy CSV'}
          </Button>
          <Button
            variant="secondary"
            size="sm"
            onClick={() => void handleDownload('production')}
            disabled={downloadingReport !== null}
          >
            <Download className="h-4 w-4" />
            {downloadingReport === 'production' ? 'Exporting...' : 'Production CSV'}
          </Button>
        </div>
      </div>

      {energyQuery.isError || productionQuery.isError ? (
        <ErrorState
          message="Energy or production data could not be loaded."
          onRetry={() => {
            void energyQuery.refetch();
            void productionQuery.refetch();
          }}
        />
      ) : (
        <>
          {energyQuery.isLoading || productionQuery.isLoading ? (
            <Skeleton className="h-32" />
          ) : (
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-slate-400">Total Energy Consumed</p>
                  <p className="mt-1 text-2xl font-bold text-slate-50">
                    {formatNumber((energyData?.total_energy_kwh ?? 0) / 1000, 1)} MWh
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-slate-400">Total Cement Production</p>
                  <p className="mt-1 text-2xl font-bold text-emerald-400">
                    {formatNumber(prodData?.total_cement_tonnes ?? 0, 0)} t
                  </p>
                  <p className="text-[11px] text-slate-400 mt-0.5">
                    Target Achievement: {prodData?.target_achievement_pct ?? 0}%
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-slate-400">Energy Intensity</p>
                  <p className="mt-1 text-2xl font-bold text-gold-400">
                    {formatNumber(energyData?.overall_energy_intensity ?? 0, 2)} kWh/t
                  </p>
                </CardContent>
              </Card>
              <Card>
                <CardContent className="p-4">
                  <p className="text-xs text-slate-400">Estimated CO2 (Configurable Factor)</p>
                  <p className="mt-1 text-2xl font-bold text-slate-50">
                    {formatNumber((energyData?.total_estimated_co2_kg ?? 0) / 1000, 1)} t CO2
                  </p>
                </CardContent>
              </Card>
            </div>
          )}

          {energyData?.emissions_disclaimer && (
            <div className="rounded-lg border border-charcoal-700 bg-charcoal-900 px-4 py-2.5 text-xs text-slate-300 flex items-center gap-2">
              <Zap className="h-4 w-4 text-gold-400 shrink-0" />
              <span>{energyData.emissions_disclaimer}</span>
            </div>
          )}

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Energy Intensity Trend (kWh/tonne)</CardTitle>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={energyData?.daily_trend ?? []}>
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
                    <Line
                      type="monotone"
                      dataKey="energy_intensity"
                      name="Intensity (kWh/t)"
                      stroke="rgb(var(--gold-500))"
                      strokeWidth={2}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle>Production Output ({granularity})</CardTitle>
                <Select
                  value={granularity}
                  onChange={(e) => setGranularity(e.target.value as 'daily' | 'weekly' | 'monthly')}
                  className="w-32 h-8 text-xs"
                >
                  <option value="daily">Daily</option>
                  <option value="weekly">Weekly</option>
                  <option value="monthly">Monthly</option>
                </Select>
              </CardHeader>
              <CardContent className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={prodSeries}>
                    <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                    <XAxis dataKey={prodKey} stroke="rgb(var(--chart-label))" fontSize={11} />
                    <YAxis stroke="rgb(var(--chart-label))" fontSize={11} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                        borderColor: 'rgb(var(--chart-tooltip-border))',
                        color: 'rgb(var(--limestone))',
                      }}
                    />
                    <Legend />
                    <Bar dataKey="cement_tonnes" name="Cement (t)" fill="rgb(var(--operational))" />
                    <Bar dataKey="clinker_tonnes" name="Clinker (t)" fill="rgb(var(--gold-500))" />
                    <Bar dataKey="target_tonnes" name="Target (t)" fill="rgb(var(--cement))" />
                  </BarChart>
                </ResponsiveContainer>
              </CardContent>
            </Card>
          </div>

          {/* Equipment-Wise Energy & Efficiency Table */}
          <Card>
            <CardHeader>
              <CardTitle>Equipment-Wise Energy Consumption &amp; Efficiency Comparison</CardTitle>
              {effData?.best_performing_equipment && (
                <span className="text-xs text-emerald-400">
                  Most Efficient: {effData.best_performing_equipment}
                </span>
              )}
            </CardHeader>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-charcoal-700 text-slate-400 uppercase">
                  <tr>
                    <th className="px-4 py-3">Equipment</th>
                    <th className="px-4 py-3">Energy (kWh)</th>
                    <th className="px-4 py-3">Production (t)</th>
                    <th className="px-4 py-3">Intensity (kWh/t)</th>
                    <th className="px-4 py-3">Est. CO2 (kg)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-charcoal-700/60">
                  {(energyData?.equipment_breakdown ?? []).map(
                    (row: {
                      equipment_id: string;
                      equipment_name: string;
                      energy_kwh: number;
                      production_tonnes: number;
                      energy_intensity: number;
                      estimated_co2_kg: number;
                    }) => (
                      <tr key={row.equipment_id}>
                        <td className="px-4 py-2.5 font-medium text-slate-100">
                          <span className="font-mono text-gold-400 mr-2">{row.equipment_id}</span>
                          {row.equipment_name}
                        </td>
                        <td className="px-4 py-2.5 font-mono">{formatNumber(row.energy_kwh, 0)}</td>
                        <td className="px-4 py-2.5 font-mono">
                          {formatNumber(row.production_tonnes, 0)}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-gold-400">
                          {formatNumber(row.energy_intensity, 2)}
                        </td>
                        <td className="px-4 py-2.5 font-mono">
                          {formatNumber(row.estimated_co2_kg, 0)}
                        </td>
                      </tr>
                    ),
                  )}
                </tbody>
              </table>
            </div>
          </Card>
          {efficiencyQuery.isError && (
            <ErrorState
              message="Equipment efficiency breakdown could not be loaded."
              onRetry={() => void efficiencyQuery.refetch()}
            />
          )}
        </>
      )}
    </div>
  );
};

import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Download, FileSpreadsheet } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { ErrorState } from '@/components/ui/StateDisplay';
import { useToast } from '@/context/ToastContext';
import { analyticsApi, equipmentApi } from '@/services/api';

const REPORT_TYPES = [
  {
    key: 'equipment',
    title: 'Equipment Inventory Report',
    description: 'Asset registry, health scores, failure risks, and latest sensor values.',
  },
  {
    key: 'sensors',
    title: 'Sensor Telemetry History',
    description: 'Time-series temperature, vibration, RPM, torque, power, and anomaly flags.',
  },
  {
    key: 'predictions',
    title: 'ML Failure Prediction History',
    description: 'Logged failure probabilities, risk classifications, and model versions.',
  },
  {
    key: 'alerts',
    title: 'Operational Alert History',
    description: 'Triggered warnings, critical alerts, acknowledgement, and resolution audit.',
  },
  {
    key: 'maintenance',
    title: 'Maintenance Work Orders',
    description: 'Open, scheduled, in-progress, and completed maintenance records.',
  },
  {
    key: 'energy',
    title: 'Energy Consumption & Intensity',
    description: 'Daily kWh, kWh/tonne intensity, and estimated CO2 using configurable factor.',
  },
  {
    key: 'production',
    title: 'Production Output Report',
    description: 'Clinker and cement tonnage vs targets across plant sections.',
  },
];

export const ReportsPage: React.FC = () => {
  const { pushToast } = useToast();
  const [startDate, setStartDate] = useState(
    new Date(Date.now() - 14 * 86400000).toISOString().slice(0, 10),
  );
  const [endDate, setEndDate] = useState(new Date().toISOString().slice(0, 10));
  const [equipmentId, setEquipmentId] = useState('');
  const [downloadingKey, setDownloadingKey] = useState<string | null>(null);

  const equipmentQuery = useQuery({
    queryKey: ['reports-equipment'],
    queryFn: () => equipmentApi.list({ page_size: 50 }),
  });

  const handleDownload = async (reportKey: string) => {
    setDownloadingKey(reportKey);
    try {
      await analyticsApi.downloadReport(reportKey, {
        start_date: startDate || undefined,
        end_date: endDate || undefined,
        equipment_id: equipmentId || undefined,
      });
      pushToast(`Downloaded ${reportKey} CSV report.`, 'success');
    } catch {
      pushToast(`Failed to download ${reportKey} report.`, 'error');
    } finally {
      setDownloadingKey(null);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-bold text-slate-50">Operational CSV Reports</h1>
        <p className="text-xs text-slate-400">
          Export filtered operational, maintenance, ML, and energy datasets as CSV
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Report Filters</CardTitle>
        </CardHeader>
        <CardContent className="grid grid-cols-1 gap-4 sm:grid-cols-3">
          <div>
            <label className="text-xs text-slate-400">Start Date</label>
            <Input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} />
          </div>
          <div>
            <label className="text-xs text-slate-400">End Date</label>
            <Input type="date" value={endDate} onChange={(e) => setEndDate(e.target.value)} />
          </div>
          <div>
            <label className="text-xs text-slate-400">Equipment Filter (Optional)</label>
            <Select value={equipmentId} onChange={(e) => setEquipmentId(e.target.value)}>
              <option value="">All Equipment</option>
              {equipmentQuery.data?.items.map((eq) => (
                <option key={eq.id} value={eq.id}>
                  {eq.id} — {eq.name}
                </option>
              ))}
            </Select>
          </div>
        </CardContent>
      </Card>
      {equipmentQuery.isError && (
        <ErrorState
          message="Equipment options could not be loaded for report filtering."
          onRetry={() => void equipmentQuery.refetch()}
        />
      )}

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-3">
        {REPORT_TYPES.map((rep) => (
          <Card key={rep.key} className="flex flex-col justify-between">
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <FileSpreadsheet className="h-4 w-4 text-gold-400" />
                {rep.title}
              </CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col justify-between flex-1 gap-4">
              <p className="text-xs text-slate-400">{rep.description}</p>
              <Button
                variant="secondary"
                size="sm"
                onClick={() => void handleDownload(rep.key)}
                disabled={downloadingKey === rep.key}
              >
                <Download className="h-4 w-4" />
                {downloadingKey === rep.key ? 'Exporting...' : 'Download CSV'}
              </Button>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
};

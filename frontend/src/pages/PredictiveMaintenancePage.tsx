import React, { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { BrainCircuit, Play, ShieldAlert } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/Card';
import { Input, Select } from '@/components/ui/Input';
import { Skeleton } from '@/components/ui/Skeleton';
import { EmptyState, ErrorState } from '@/components/ui/StateDisplay';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { equipmentApi, predictionsApi } from '@/services/api';
import type { PredictionResult } from '@/types/api';
import { formatDateTime, formatPercent } from '@/utils/formatters';

export const PredictiveMaintenancePage: React.FC = () => {
  const queryClient = useQueryClient();
  const { hasPermission } = useAuth();
  const { pushToast } = useToast();

  const [selectedEq, setSelectedEq] = useState('EQ-006');
  const [customInputs, setCustomInputs] = useState({
    air_temperature: '306.0',
    process_temperature: '328.0',
    rotational_speed: '1320',
    torque: '65.0',
    tool_wear: '210',
    vibration: '5.4',
    operating_hours: '8400',
    power_consumption: '420',
  });
  const [latestResult, setLatestResult] = useState<PredictionResult | null>(null);
  const [batchResults, setBatchResults] = useState<PredictionResult[] | null>(null);

  const equipmentQuery = useQuery({
    queryKey: ['pm-equipment'],
    queryFn: () => equipmentApi.list({ page_size: 50 }),
  });

  const metricsQuery = useQuery({
    queryKey: ['ml-model-metrics'],
    queryFn: () => predictionsApi.modelMetrics(),
  });

  const historyQuery = useQuery({
    queryKey: ['prediction-history'],
    queryFn: () => predictionsApi.history({ page_size: 15 }),
  });
  const equipmentList = equipmentQuery.data;
  const metrics = metricsQuery.data;
  const history = historyQuery.data;

  const predictOneMutation = useMutation({
    mutationFn: () =>
      predictionsApi.predict({
        equipment_id: selectedEq,
        air_temperature: Number(customInputs.air_temperature),
        process_temperature: Number(customInputs.process_temperature),
        rotational_speed: Number(customInputs.rotational_speed),
        torque: Number(customInputs.torque),
        tool_wear: Number(customInputs.tool_wear),
        vibration: Number(customInputs.vibration),
        operating_hours: Number(customInputs.operating_hours),
        power_consumption: Number(customInputs.power_consumption),
      }),
    onSuccess: (res) => {
      setLatestResult(res);
      pushToast(
        `${res.equipment_id}: ${formatPercent(res.failure_probability)} (${res.risk_level})`,
        res.risk_level === 'CRITICAL' || res.risk_level === 'HIGH' ? 'warning' : 'success',
      );
      void queryClient.invalidateQueries({ queryKey: ['prediction-history'] });
      void queryClient.invalidateQueries({ queryKey: ['equipment-list'] });
    },
    onError: () => pushToast('ML prediction request failed.', 'error'),
  });

  const batchMutation = useMutation({
    mutationFn: () => predictionsApi.batch(),
    onSuccess: (res) => {
      setBatchResults(res);
      pushToast(`Scored ${res.length} equipment assets.`, 'success');
      void queryClient.invalidateQueries({ queryKey: ['prediction-history'] });
      void queryClient.invalidateQueries({ queryKey: ['equipment-list'] });
    },
    onError: () => pushToast('Batch prediction failed.', 'error'),
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h1 className="text-xl font-bold text-slate-50">
            AI Predictive Maintenance &amp; Model Intelligence
          </h1>
          <p className="text-xs text-slate-400">
            Prototype failure risk classification trained on synthetic educational data modeled
            after AI4I 2020
          </p>
        </div>
        {hasPermission('predictions:run') && (
          <Button onClick={() => batchMutation.mutate()} disabled={batchMutation.isPending}>
            <Play className="h-4 w-4" />
            {batchMutation.isPending ? 'Scoring Plant...' : 'Run Plant-Wide Risk Scoring'}
          </Button>
        )}
      </div>

      <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200 flex items-center gap-2">
        <ShieldAlert className="h-4 w-4 text-amber-400 shrink-0" />
        <span>
          <strong>Prototype Notice:</strong> Predictions estimate relative failure risk from
          simulated/input sensor parameters — they are not guaranteed failure dates and require
          industrial validation before operational deployment.
        </span>
      </div>

      {/* Single Equipment Inference + Result Explainability */}
      <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BrainCircuit className="h-4 w-4 text-gold-400" />
              Interactive Failure Risk Inference
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form
              onSubmit={(e) => {
                e.preventDefault();
                predictOneMutation.mutate();
              }}
              className="grid grid-cols-1 gap-3 sm:grid-cols-3"
            >
              {equipmentQuery.isError && (
                <div className="sm:col-span-3">
                  <ErrorState
                    message="Equipment choices could not be loaded."
                    onRetry={() => void equipmentQuery.refetch()}
                  />
                </div>
              )}
              <div className="sm:col-span-3">
                <label className="text-xs text-slate-400">Target Equipment</label>
                <Select value={selectedEq} onChange={(e) => setSelectedEq(e.target.value)}>
                  {equipmentList?.items.map((eq) => (
                    <option key={eq.id} value={eq.id}>
                      {eq.id} — {eq.name} ({eq.equipment_type})
                    </option>
                  ))}
                </Select>
              </div>
              {Object.entries(customInputs).map(([key, val]) => (
                <div key={key}>
                  <label className="text-xs text-slate-400 capitalize">
                    {key.replace(/_/g, ' ')}
                  </label>
                  <Input
                    type="number"
                    step="any"
                    value={val}
                    onChange={(e) =>
                      setCustomInputs((prev) => ({ ...prev, [key]: e.target.value }))
                    }
                    required
                  />
                </div>
              ))}
              <div className="sm:col-span-3 pt-2">
                <Button
                  type="submit"
                  disabled={
                    !hasPermission('predictions:run') ||
                    predictOneMutation.isPending ||
                    equipmentQuery.isError
                  }
                >
                  {predictOneMutation.isPending ? 'Evaluating...' : 'Predict Failure Risk'}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>

        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle>Prediction Output &amp; Top Contributing Factors</CardTitle>
          </CardHeader>
          <CardContent>
            {!latestResult ? (
              <p className="text-xs text-slate-400 py-8 text-center">
                Submit sensor parameters or run plant-wide scoring to inspect failure probability
                and local feature contributions.
              </p>
            ) : (
              <div className="space-y-4">
                <div className="flex items-center justify-between rounded-lg border border-charcoal-700 bg-charcoal-900 p-4">
                  <div>
                    <p className="text-xs text-slate-400">
                      {latestResult.equipment_id} • Model v{latestResult.model_version}
                    </p>
                    <p className="text-3xl font-bold text-gold-400 mt-1">
                      {formatPercent(latestResult.failure_probability)}
                    </p>
                  </div>
                  <div className="text-right space-y-1">
                    <Badge status={latestResult.risk_level} className="text-sm px-3 py-1" />
                    <p className="text-[11px] text-slate-400">
                      Anomaly: {latestResult.is_anomaly ? 'Yes (Outlier)' : 'Normal'}
                    </p>
                  </div>
                </div>
                <p className="text-xs text-slate-200">
                  <strong>Recommended Action:</strong> {latestResult.recommended_action}
                </p>
                <div>
                  <p className="text-xs font-semibold text-slate-300 mb-2">
                    Top Contributing Features
                  </p>
                  <div className="space-y-1.5">
                    {latestResult.top_factors.map((f) => (
                      <div
                        key={f.feature}
                        className="flex items-center justify-between text-xs bg-charcoal-900/60 px-3 py-1.5 rounded"
                      >
                        <span className="font-mono text-slate-200">{f.feature}</span>
                        <span className="text-slate-400">
                          z={f.z_score} • score={f.contribution}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Batch Risk Ranking */}
      {batchResults && (
        <Card>
          <CardHeader>
            <CardTitle>Plant-Wide Failure Risk Ranking (Latest Batch Run)</CardTitle>
          </CardHeader>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-charcoal-700 text-xs uppercase text-slate-400">
                <tr>
                  <th className="px-4 py-2.5">Equipment</th>
                  <th className="px-4 py-2.5">Probability</th>
                  <th className="px-4 py-2.5">Risk Level</th>
                  <th className="px-4 py-2.5">Anomaly</th>
                  <th className="px-4 py-2.5">Recommended Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-charcoal-700/60">
                {batchResults.map((r) => (
                  <tr key={r.equipment_id}>
                    <td className="px-4 py-2.5 font-medium text-slate-100">
                      {r.equipment_id} — {r.equipment_name}
                    </td>
                    <td className="px-4 py-2.5 font-mono text-gold-400">
                      {formatPercent(r.failure_probability)}
                    </td>
                    <td className="px-4 py-2.5">
                      <Badge status={r.risk_level} />
                    </td>
                    <td className="px-4 py-2.5 text-xs">
                      {r.is_anomaly ? (
                        <span className="text-red-400 font-semibold">Anomaly Detected</span>
                      ) : (
                        <span className="text-slate-400">Nominal</span>
                      )}
                    </td>
                    <td className="px-4 py-2.5 text-xs text-slate-300">{r.recommended_action}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Model Comparison & Feature Importance */}
      {metricsQuery.isLoading ? (
        <Skeleton className="h-72" />
      ) : metricsQuery.isError ? (
        <ErrorState
          message="Model evaluation metrics could not be loaded."
          onRetry={() => void metricsQuery.refetch()}
        />
      ) : !metrics ? (
        <ErrorState message="The API returned no model evaluation metrics." />
      ) : (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <Card className="lg:col-span-7">
            <CardHeader>
              <CardTitle>
                Model Evaluation Comparison (Selected: {metrics.selected_model} v
                {metrics.model_version})
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-xs text-slate-400">{metrics.selection_criterion}</p>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-charcoal-700 text-slate-400 uppercase">
                    <tr>
                      <th className="py-2 pr-3">Model</th>
                      <th className="py-2 pr-3">Accuracy</th>
                      <th className="py-2 pr-3">Precision</th>
                      <th className="py-2 pr-3">Recall</th>
                      <th className="py-2 pr-3">F1</th>
                      <th className="py-2 pr-3">ROC-AUC</th>
                      <th className="py-2 pr-3">PR-AUC</th>
                      <th className="py-2">Cost (5*FN+FP)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-charcoal-700/60">
                    {metrics.model_comparisons.map((m) => (
                      <tr
                        key={m.model_name}
                        className={
                          m.model_name === metrics.selected_model ? 'bg-gold-500/10' : undefined
                        }
                      >
                        <td className="py-2 pr-3 font-semibold text-slate-100">{m.model_name}</td>
                        <td className="py-2 pr-3 font-mono">{m.accuracy}</td>
                        <td className="py-2 pr-3 font-mono">{m.precision}</td>
                        <td className="py-2 pr-3 font-mono">{m.recall}</td>
                        <td className="py-2 pr-3 font-mono">{m.f1_score}</td>
                        <td className="py-2 pr-3 font-mono">{m.roc_auc}</td>
                        <td className="py-2 pr-3 font-mono">{m.pr_auc}</td>
                        <td className="py-2 font-mono font-bold text-gold-400">
                          {m.expected_cost}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="rounded-lg border border-charcoal-700 bg-charcoal-900 p-3 text-xs text-slate-300">
                <strong>Selected Model Confusion Matrix:</strong> TN=
                {metrics.selected_metrics.confusion_matrix.tn}, FP=
                {metrics.selected_metrics.confusion_matrix.fp}, FN=
                {metrics.selected_metrics.confusion_matrix.fn}, TP=
                {metrics.selected_metrics.confusion_matrix.tp}
              </div>
            </CardContent>
          </Card>

          <Card className="lg:col-span-5">
            <CardHeader>
              <CardTitle>Top Feature Importances</CardTitle>
            </CardHeader>
            <CardContent className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart
                  data={metrics.feature_importances.slice(0, 8)}
                  layout="vertical"
                  margin={{ left: 30 }}
                >
                  <CartesianGrid strokeDasharray="3 3" stroke="rgb(var(--chart-grid))" />
                  <XAxis type="number" stroke="rgb(var(--chart-label))" fontSize={11} />
                  <YAxis
                    type="category"
                    dataKey="feature"
                    stroke="rgb(var(--chart-label))"
                    fontSize={10}
                    width={115}
                  />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: 'rgb(var(--chart-tooltip-bg))',
                      borderColor: 'rgb(var(--chart-tooltip-border))',
                      color: 'rgb(var(--limestone))',
                    }}
                  />
                  <Bar dataKey="importance" fill="rgb(var(--gold-500))" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </CardContent>
          </Card>
        </div>
      )}

      {/* Prediction History */}
      <Card>
        <CardHeader>
          <CardTitle>Recent Prediction History</CardTitle>
        </CardHeader>
        {historyQuery.isError ? (
          <div className="p-4">
            <ErrorState
              message="Prediction history could not be loaded."
              onRetry={() => void historyQuery.refetch()}
            />
          </div>
        ) : historyQuery.isLoading ? (
          <div className="p-4">
            <Skeleton className="h-48" />
          </div>
        ) : !history?.items.length ? (
          <div className="p-4">
            <EmptyState
              title="No prediction history"
              description="Run a prediction to record model output for this plant."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-charcoal-700 text-slate-400 uppercase">
                <tr>
                  <th className="px-4 py-2.5">Timestamp</th>
                  <th className="px-4 py-2.5">Equipment</th>
                  <th className="px-4 py-2.5">Probability</th>
                  <th className="px-4 py-2.5">Risk</th>
                  <th className="px-4 py-2.5">Model</th>
                  <th className="px-4 py-2.5">Recommended Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-charcoal-700/60">
                {history.items.map((h) => (
                  <tr key={h.id}>
                    <td className="px-4 py-2.5 text-slate-400">{formatDateTime(h.predicted_at)}</td>
                    <td className="px-4 py-2.5 font-mono text-gold-400">{h.equipment_id}</td>
                    <td className="px-4 py-2.5 font-mono">
                      {formatPercent(h.failure_probability)}
                    </td>
                    <td className="px-4 py-2.5">
                      <Badge status={h.risk_level} />
                    </td>
                    <td className="px-4 py-2.5 text-slate-400">v{h.model_version}</td>
                    <td className="px-4 py-2.5 text-slate-300">{h.recommended_action}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
};

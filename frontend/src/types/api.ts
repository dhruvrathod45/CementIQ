export interface UserProfile {
  id: number;
  email: string;
  full_name: string;
  role: string;
  permissions: string[];
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: UserProfile;
}

export interface DemoAccount {
  email: string;
  password: string;
  role: string;
  access_level: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export type EquipmentStatus = 'Operational' | 'Warning' | 'Critical' | 'Maintenance' | 'Offline';

export interface Equipment {
  id: string;
  name: string;
  equipment_type: string;
  plant_section: string;
  operating_status: EquipmentStatus;
  installation_date: string;
  last_maintenance_date: string | null;
  next_maintenance_date: string | null;
  health_score: number;
  current_failure_risk: number;
  operating_hours: number;
  temperature: number;
  air_temperature: number;
  vibration: number;
  power_consumption: number;
  rpm: number;
  torque: number;
  tool_wear: number;
  pressure: number | null;
  created_at: string;
  updated_at: string;
}

export interface SensorReading {
  id: number;
  equipment_id: string;
  recorded_at: string;
  air_temperature: number;
  process_temperature: number;
  temperature_c: number;
  vibration: number;
  rpm: number;
  torque: number;
  pressure: number | null;
  power_consumption: number;
  operating_hours: number;
  tool_wear: number;
  is_anomaly: boolean;
  anomaly_score: number | null;
  is_simulated: boolean;
}

export interface SensorLatestItem {
  equipment_id: string;
  equipment_name: string;
  equipment_type: string;
  plant_section: string;
  operating_status: string;
  latest_reading: SensorReading | null;
}

export interface PredictionFactor {
  feature: string;
  z_score: number;
  importance: number;
  contribution: number;
}

export interface PredictionResult {
  equipment_id: string;
  equipment_name?: string;
  failure_probability: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  recommended_action: string;
  model_version: string;
  is_anomaly: boolean;
  anomaly_score: number | null;
  top_factors: PredictionFactor[];
  prototype_notice: string;
}

export interface PredictionHistoryItem {
  id: number;
  equipment_id: string;
  failure_probability: number;
  risk_level: string;
  recommended_action: string;
  model_version: string;
  is_anomaly: boolean;
  anomaly_score: number | null;
  top_factors: PredictionFactor[];
  predicted_at: string;
}

export interface ModelComparisonRow {
  model_name: string;
  accuracy: number;
  precision: number;
  recall: number;
  f1_score: number;
  f2_score: number;
  roc_auc: number;
  pr_auc: number;
  confusion_matrix: { tn: number; fp: number; fn: number; tp: number };
  expected_cost: number;
}

export interface ModelMetrics {
  model_version: string;
  selected_model: string;
  selection_criterion: string;
  trained_at: string;
  dataset_summary: Record<string, number>;
  model_comparisons: ModelComparisonRow[];
  selected_metrics: ModelComparisonRow;
  feature_importances: { feature: string; importance: number }[];
  anomaly_detector: Record<string, unknown>;
  disclaimer: string;
}

export interface AlertItem {
  id: number;
  equipment_id: string;
  alert_type: string;
  severity: 'INFO' | 'WARNING' | 'HIGH' | 'CRITICAL';
  status: 'OPEN' | 'ACKNOWLEDGED' | 'RESOLVED';
  title: string;
  description: string;
  metric_value: number | null;
  threshold_value: number | null;
  triggered_at: string;
  acknowledged_at: string | null;
  acknowledged_by: string | null;
  resolved_at: string | null;
  resolved_by: string | null;
  resolution_notes: string | null;
}

export interface MaintenanceOrder {
  id: number;
  order_code: string;
  equipment_id: string;
  title: string;
  description: string;
  priority: 'Low' | 'Medium' | 'High' | 'Critical';
  status: 'Open' | 'Scheduled' | 'In Progress' | 'Completed' | 'Cancelled';
  assigned_to: string;
  created_by_id: number | null;
  scheduled_date: string | null;
  completed_date: string | null;
  notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface DashboardOverview {
  plant_name: string;
  is_simulated_data: boolean;
  last_updated: string;
  simulator_running: boolean;
  kpis: {
    total_equipment: number;
    operational_equipment: number;
    equipment_at_risk: number;
    critical_alerts: number;
    average_health_score: number;
    total_energy_kwh: number;
    total_production_tonnes: number;
    energy_intensity_kwh_per_tonne: number;
  };
  recent_alerts: {
    id: number;
    equipment_id: string;
    alert_type: string;
    severity: string;
    status: string;
    title: string;
    triggered_at: string;
  }[];
  high_risk_equipment: {
    id: string;
    name: string;
    equipment_type: string;
    plant_section: string;
    operating_status: string;
    health_score: number;
    current_failure_risk: number;
  }[];
}

export interface DashboardAnalytics {
  health_distribution: { bucket: string; count: number }[];
  risk_distribution: { risk_level: string; count: number }[];
  energy_over_time: { date: string; energy_kwh: number }[];
  production_over_time: { date: string; cement_tonnes: number; target_tonnes: number }[];
  temperature_trends: { timestamp: string; avg_temperature_c: number; max_temperature_c: number }[];
  vibration_trends: { timestamp: string; avg_vibration_mms: number; max_vibration_mms: number }[];
  maintenance_history: { status: string; count: number }[];
}

export interface EnergyAnalytics {
  total_energy_kwh: number;
  total_production_tonnes: number;
  overall_energy_intensity: number;
  total_estimated_co2_kg: number;
  emission_factor_kg_co2_per_kwh: number;
  emissions_disclaimer: string;
  daily_trend: {
    date: string;
    energy_kwh: number;
    production_tonnes: number;
    energy_intensity: number;
  }[];
  equipment_breakdown: {
    equipment_id: string;
    equipment_name: string;
    energy_kwh: number;
    production_tonnes: number;
    energy_intensity: number;
    estimated_co2_kg: number;
  }[];
}

export interface SimulatorStatus {
  running: boolean;
  interval_seconds: number;
  ticks_completed: number;
  started_at: string | null;
  last_tick_at: string | null;
  is_simulated: boolean;
}

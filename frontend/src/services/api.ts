import axios from 'axios';
import type {
  AlertItem,
  DashboardAnalytics,
  DashboardOverview,
  DemoAccount,
  Equipment,
  EnergyAnalytics,
  MaintenanceOrder,
  ModelMetrics,
  PaginatedResponse,
  PredictionHistoryItem,
  PredictionResult,
  SensorLatestItem,
  SensorReading,
  SimulatorStatus,
  TokenResponse,
  UserProfile,
} from '@/types/api';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export const WS_BASE_URL = import.meta.env.VITE_WS_BASE_URL || 'ws://localhost:8000';

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 15000,
});

apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem('cementiq_access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise: Promise<string | null> | null = null;

apiClient.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status === 401 && !original?._retry && !original?.url?.includes('/auth/')) {
      original._retry = true;
      const refreshToken = localStorage.getItem('cementiq_refresh_token');
      if (refreshToken) {
        try {
          if (!refreshPromise) {
            refreshPromise = axios
              .post<TokenResponse>(`${API_BASE_URL}/auth/refresh`, { refresh_token: refreshToken })
              .then((res) => {
                localStorage.setItem('cementiq_access_token', res.data.access_token);
                localStorage.setItem('cementiq_refresh_token', res.data.refresh_token);
                return res.data.access_token;
              })
              .catch(() => {
                localStorage.removeItem('cementiq_access_token');
                localStorage.removeItem('cementiq_refresh_token');
                return null;
              })
              .finally(() => {
                refreshPromise = null;
              });
          }
          const newToken = await refreshPromise;
          if (newToken) {
            original.headers.Authorization = `Bearer ${newToken}`;
            return apiClient(original);
          }
        } catch {
          // fall through
        }
      }
    }
    return Promise.reject(error);
  },
);

export const authApi = {
  demoAccounts: async () => (await apiClient.get<DemoAccount[]>('/auth/demo-accounts')).data,
  login: async (email: string, password: string) =>
    (await apiClient.post<TokenResponse>('/auth/login', { email, password })).data,
  logout: async () => (await apiClient.post('/auth/logout')).data,
  me: async () => (await apiClient.get<UserProfile>('/auth/me')).data,
};

export const dashboardApi = {
  overview: async (params?: { plant_section?: string; equipment_id?: string }) =>
    (await apiClient.get<DashboardOverview>('/dashboard/overview', { params })).data,
  analytics: async (params?: {
    start_date?: string;
    end_date?: string;
    equipment_id?: string;
    plant_section?: string;
  }) => (await apiClient.get<DashboardAnalytics>('/dashboard/analytics', { params })).data,
};

export const equipmentApi = {
  list: async (params?: {
    search?: string;
    equipment_type?: string;
    plant_section?: string;
    operating_status?: string;
    page?: number;
    page_size?: number;
  }) => (await apiClient.get<PaginatedResponse<Equipment>>('/equipment', { params })).data,
  get: async (id: string) => (await apiClient.get<Equipment>(`/equipment/${id}`)).data,
  create: async (payload: Partial<Equipment>) =>
    (await apiClient.post<Equipment>('/equipment', payload)).data,
  update: async (id: string, payload: Partial<Equipment>) =>
    (await apiClient.patch<Equipment>(`/equipment/${id}`, payload)).data,
  remove: async (id: string) => (await apiClient.delete(`/equipment/${id}`)).data,
};

export const sensorsApi = {
  latest: async () => (await apiClient.get<SensorLatestItem[]>('/sensors/latest')).data,
  history: async (equipmentId: string, params?: { page?: number; page_size?: number }) =>
    (
      await apiClient.get<PaginatedResponse<SensorReading>>(`/sensors/history/${equipmentId}`, {
        params,
      })
    ).data,
  ingest: async (payload: Record<string, unknown>) =>
    (await apiClient.post<SensorReading>('/sensors/readings', payload)).data,
};

export const predictionsApi = {
  predict: async (payload: Record<string, unknown>) =>
    (await apiClient.post<PredictionResult>('/predictions/predict', payload)).data,
  batch: async (equipment_ids?: string[]) =>
    (await apiClient.post<PredictionResult[]>('/predictions/batch', { equipment_ids })).data,
  history: async (params?: {
    equipment_id?: string;
    risk_level?: string;
    page?: number;
    page_size?: number;
  }) =>
    (
      await apiClient.get<PaginatedResponse<PredictionHistoryItem>>('/predictions/history', {
        params,
      })
    ).data,
  modelMetrics: async () => (await apiClient.get<ModelMetrics>('/predictions/model-metrics')).data,
};

export const alertsApi = {
  list: async (params?: {
    severity?: string;
    status?: string;
    equipment_id?: string;
    page?: number;
    page_size?: number;
  }) => (await apiClient.get<PaginatedResponse<AlertItem>>('/alerts', { params })).data,
  acknowledge: async (id: number) =>
    (await apiClient.patch<AlertItem>(`/alerts/${id}/acknowledge`)).data,
  resolve: async (id: number, resolution_notes?: string) =>
    (await apiClient.patch<AlertItem>(`/alerts/${id}/resolve`, { resolution_notes })).data,
};

export const maintenanceApi = {
  list: async (params?: {
    equipment_id?: string;
    status?: string;
    priority?: string;
    page?: number;
    page_size?: number;
  }) => (await apiClient.get<PaginatedResponse<MaintenanceOrder>>('/maintenance', { params })).data,
  create: async (payload: Record<string, unknown>) =>
    (await apiClient.post<MaintenanceOrder>('/maintenance', payload)).data,
  update: async (id: number, payload: Record<string, unknown>) =>
    (await apiClient.patch<MaintenanceOrder>(`/maintenance/${id}`, payload)).data,
  history: async (equipmentId: string, params?: { page?: number; page_size?: number }) =>
    (
      await apiClient.get<PaginatedResponse<MaintenanceOrder>>(
        `/maintenance/history/${equipmentId}`,
        { params },
      )
    ).data,
};

export const analyticsApi = {
  energy: async (params?: { start_date?: string; end_date?: string; equipment_id?: string }) =>
    (await apiClient.get<EnergyAnalytics>('/analytics/energy', { params })).data,
  production: async (params?: { start_date?: string; end_date?: string; plant_section?: string }) =>
    (await apiClient.get('/analytics/production', { params })).data,
  efficiency: async (params?: { start_date?: string; end_date?: string }) =>
    (await apiClient.get('/analytics/efficiency', { params })).data,
  downloadReport: async (
    report_type: string,
    params?: { start_date?: string; end_date?: string; equipment_id?: string },
  ) => {
    const res = await apiClient.get('/reports/export', {
      params: { report_type, ...params },
      responseType: 'blob',
    });
    const disposition = res.headers['content-disposition'] as string | undefined;
    const match = disposition?.match(/filename="(.+)"/);
    const filename = match ? match[1] : `cementiq_${report_type}_report.csv`;
    const url = window.URL.createObjectURL(
      new Blob([res.data], { type: 'text/csv;charset=utf-8;' }),
    );
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
};

export const simulatorApi = {
  status: async () => (await apiClient.get<SimulatorStatus>('/simulator/status')).data,
  start: async (interval_seconds?: number) =>
    (await apiClient.post<SimulatorStatus>('/simulator/start', { interval_seconds })).data,
  stop: async () => (await apiClient.post<SimulatorStatus>('/simulator/stop')).data,
};

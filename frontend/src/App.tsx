import React, { Suspense, lazy } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { AppShell } from '@/components/layout/AppShell';
import { Skeleton } from '@/components/ui/Skeleton';
import { AuthProvider, useAuth } from '@/context/AuthContext';
import { ToastProvider } from '@/context/ToastContext';
import { ThemeProvider } from '@/context/ThemeContext';

const LoginPage = lazy(() =>
  import('@/pages/LoginPage').then(({ LoginPage }) => ({ default: LoginPage })),
);
const AlertsPage = lazy(() =>
  import('@/pages/AlertsPage').then(({ AlertsPage }) => ({ default: AlertsPage })),
);
const EnergyProductionPage = lazy(() =>
  import('@/pages/EnergyProductionPage').then(({ EnergyProductionPage }) => ({
    default: EnergyProductionPage,
  })),
);
const EquipmentDetailPage = lazy(() =>
  import('@/pages/EquipmentDetailPage').then(({ EquipmentDetailPage }) => ({
    default: EquipmentDetailPage,
  })),
);
const EquipmentListPage = lazy(() =>
  import('@/pages/EquipmentListPage').then(({ EquipmentListPage }) => ({
    default: EquipmentListPage,
  })),
);
const MaintenancePage = lazy(() =>
  import('@/pages/MaintenancePage').then(({ MaintenancePage }) => ({ default: MaintenancePage })),
);
const OverviewPage = lazy(() =>
  import('@/pages/OverviewPage').then(({ OverviewPage }) => ({ default: OverviewPage })),
);
const PredictiveMaintenancePage = lazy(() =>
  import('@/pages/PredictiveMaintenancePage').then(({ PredictiveMaintenancePage }) => ({
    default: PredictiveMaintenancePage,
  })),
);
const ReportsPage = lazy(() =>
  import('@/pages/ReportsPage').then(({ ReportsPage }) => ({ default: ReportsPage })),
);
const SensorMonitoringPage = lazy(() =>
  import('@/pages/SensorMonitoringPage').then(({ SensorMonitoringPage }) => ({
    default: SensorMonitoringPage,
  })),
);
const SettingsPage = lazy(() =>
  import('@/pages/SettingsPage').then(({ SettingsPage }) => ({ default: SettingsPage })),
);

const PageLoadingFallback = () => (
  <div className="min-h-64 space-y-4" role="status" aria-label="Loading page">
    <Skeleton className="h-8 w-56" />
    <Skeleton className="h-28 w-full" />
    <Skeleton className="h-64 w-full" />
  </div>
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  if (isLoading) {
    return (
      <div className="min-h-screen bg-charcoal-950 p-8">
        <Skeleton className="h-12 w-48 mb-6" />
        <Skeleton className="h-80 w-full" />
      </div>
    );
  }
  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }
  return <>{children}</>;
};

export const AppRoutes: React.FC = () => (
  <Suspense fallback={<PageLoadingFallback />}>
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <AppShell />
          </ProtectedRoute>
        }
      >
        <Route index element={<OverviewPage />} />
        <Route path="operations" element={<OverviewPage />} />
        <Route path="equipment" element={<EquipmentListPage />} />
        <Route path="equipment/:id" element={<EquipmentDetailPage />} />
        <Route path="predictive-maintenance" element={<PredictiveMaintenancePage />} />
        <Route path="sensors" element={<SensorMonitoringPage />} />
        <Route path="energy-production" element={<EnergyProductionPage />} />
        <Route path="maintenance" element={<MaintenancePage />} />
        <Route path="alerts" element={<AlertsPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="settings" element={<SettingsPage />} />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  </Suspense>
);

export function App() {
  return (
    <ThemeProvider>
      <QueryClientProvider client={queryClient}>
        <ToastProvider>
          <AuthProvider>
            <BrowserRouter>
              <AppRoutes />
            </BrowserRouter>
          </AuthProvider>
        </ToastProvider>
      </QueryClientProvider>
    </ThemeProvider>
  );
}

export default App;

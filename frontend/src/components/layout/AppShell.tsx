import React, { useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  Bell,
  BrainCircuit,
  ChevronDown,
  ChevronRight,
  Cpu,
  Factory,
  FileSpreadsheet,
  LayoutDashboard,
  LogOut,
  Menu,
  Search,
  Settings,
  Wrench,
  X,
  Zap,
} from 'lucide-react';
import { useQuery } from '@tanstack/react-query';
import { useAuth } from '@/context/AuthContext';
import { useToast } from '@/context/ToastContext';
import { ThemeToggle } from '@/components/ui/ThemeToggle';
import { alertsApi } from '@/services/api';
import { cn } from '@/utils/cn';

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/operations', label: 'Plant Operations', icon: Factory },
  { to: '/equipment', label: 'Equipment Registry', icon: Cpu },
  { to: '/predictive-maintenance', label: 'Predictive Maintenance', icon: BrainCircuit },
  { to: '/sensors', label: 'Sensor Monitoring', icon: Activity },
  { to: '/energy-production', label: 'Energy & Production', icon: Zap },
  { to: '/maintenance', label: 'Maintenance Management', icon: Wrench },
  { to: '/alerts', label: 'Alerts & Incidents', icon: AlertTriangle },
  { to: '/reports', label: 'Reports & Analytics', icon: FileSpreadsheet },
  { to: '/settings', label: 'Settings', icon: Settings },
];

export const AppShell: React.FC = () => {
  const { user, logout } = useAuth();
  const { pushToast } = useToast();
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams, setSearchParams] = useSearchParams();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [searchTerm, setSearchTerm] = useState('');
  const [profileOpen, setProfileOpen] = useState(false);
  const plantSection = searchParams.get('plant_section') ?? '';
  const activeNavItem = NAV_ITEMS.filter(
    (item) =>
      item.to !== '/' &&
      (location.pathname === item.to || location.pathname.startsWith(`${item.to}/`)),
  ).sort((a, b) => b.to.length - a.to.length)[0];
  const activePage = activeNavItem?.label ?? 'Overview';
  const equipmentId = location.pathname.startsWith('/equipment/')
    ? decodeURIComponent(location.pathname.slice('/equipment/'.length))
    : null;

  const { data: openAlertsData } = useQuery({
    queryKey: ['alerts-badge'],
    queryFn: () => alertsApi.list({ status: 'OPEN', page_size: 5 }),
    refetchInterval: 20000,
  });

  const openAlertCount = openAlertsData?.total ?? 0;

  const handleGlobalSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchTerm.trim();
    if (q) {
      navigate(`/equipment?search=${encodeURIComponent(q)}`);
    } else {
      navigate('/equipment');
    }
  };

  return (
    <div className="flex min-h-screen bg-charcoal-950 text-slate-100">
      {/* Mobile Sidebar Overlay */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 z-40 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Persistent Sidebar */}
      <aside
        className={cn(
          'fixed inset-y-0 left-0 z-50 flex w-64 flex-col border-r border-charcoal-700/80 bg-charcoal-900 transition-transform duration-200 lg:static lg:translate-x-0',
          sidebarOpen ? 'translate-x-0' : '-translate-x-full',
        )}
      >
        <div className="flex h-[4.5rem] items-center justify-between border-b border-charcoal-700/80 px-5">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-md border border-gold-500/40 bg-gold-500/15">
              <Factory className="h-5 w-5 text-gold-400" />
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-limestone">CementIQ</span>
              <span className="block text-[9px] font-semibold uppercase tracking-[0.18em] text-gold-400">
                Plant Intelligence
              </span>
            </div>
          </div>
          <button
            className="lg:hidden text-slate-400 hover:text-slate-100"
            onClick={() => setSidebarOpen(false)}
            aria-label="Close sidebar"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4" aria-label="Primary Navigation">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                onClick={() => setSidebarOpen(false)}
                className={({ isActive }) =>
                  cn(
                    'relative flex items-center justify-between rounded-md px-3 py-2.5 text-[13px] font-medium transition-colors',
                    isActive
                      ? 'border border-gold-500/25 bg-gold-500/10 text-gold-400 before:absolute before:inset-y-2 before:left-0 before:w-0.5 before:bg-gold-400'
                      : 'border border-transparent text-slate-300 hover:bg-charcoal-800 hover:text-limestone',
                  )
                }
              >
                <span className="flex items-center gap-3">
                  <Icon className="h-4 w-4 shrink-0" />
                  {item.label}
                </span>
                {item.to === '/alerts' && openAlertCount > 0 && (
                  <span className="rounded-full bg-red-500/20 px-2 py-0.5 text-[11px] font-semibold text-red-400">
                    {openAlertCount}
                  </span>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="border-t border-charcoal-700/80 p-4">
          <div className="rounded-md border border-warning-500/30 bg-warning-500/10 p-3">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-amber-400">
              DEMO / SIMULATED DATA
            </p>
            <p className="mt-1 text-[11px] leading-relaxed text-slate-300">
              Synthetic educational dataset &amp; simulated telemetry. Not connected to live plant
              equipment.
            </p>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="flex flex-1 flex-col min-w-0">
        {/* Top Navigation Bar */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-charcoal-700/80 bg-charcoal-900 px-4 lg:px-6">
          <div className="flex items-center gap-2 sm:gap-3">
            <button
              className="lg:hidden rounded-lg p-2 text-slate-300 hover:bg-charcoal-800"
              onClick={() => setSidebarOpen(true)}
              aria-label="Open sidebar"
            >
              <Menu className="h-5 w-5" />
            </button>

            <div className="hidden items-center gap-2 rounded-md border border-charcoal-700 bg-charcoal-850 px-3 py-1.5 sm:flex">
              <Factory className="h-4 w-4 text-gold-400" />
              <select
                value={plantSection}
                onChange={(e) => {
                  const next = new URLSearchParams(searchParams);
                  if (e.target.value) next.set('plant_section', e.target.value);
                  else next.delete('plant_section');
                  setSearchParams(next);
                }}
                aria-label="Plant selector"
                className="max-w-56 bg-transparent text-xs font-medium text-slate-200 focus:outline-none"
              >
                <option value="" className="bg-charcoal-900">
                  CementIQ Demo Plant · All Lines
                </option>
                <option value="Pyroprocessing" className="bg-charcoal-900">
                  CementIQ Demo Plant · Pyroprocessing
                </option>
                <option value="Finish Grinding" className="bg-charcoal-900">
                  CementIQ Demo Plant · Finish Grinding
                </option>
                <option value="Raw Meal Preparation" className="bg-charcoal-900">
                  CementIQ Demo Plant · Raw Meal Preparation
                </option>
                <option value="Clinker Cooling" className="bg-charcoal-900">
                  CementIQ Demo Plant · Clinker Cooling
                </option>
                <option value="Material Handling" className="bg-charcoal-900">
                  CementIQ Demo Plant · Material Handling
                </option>
              </select>
            </div>

            <span className="hidden items-center gap-1.5 rounded-md border border-warning-500/30 bg-warning-500/10 px-2 py-1 text-[10px] font-semibold tracking-wide text-warning-500 md:inline-flex">
              <span className="h-1.5 w-1.5 rounded-full bg-warning-500" />
              SIMULATED DATA
            </span>
          </div>

          <div className="flex items-center gap-3">
            <form onSubmit={handleGlobalSearch} className="hidden items-center relative xl:flex">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 pointer-events-none" />
              <input
                type="search"
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                placeholder="Search equipment or ID..."
                aria-label="Global equipment search"
                className="w-56 rounded-lg border border-charcoal-700 bg-charcoal-850 pl-9 pr-3 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-gold-500 focus:outline-none"
              />
            </form>

            <button
              onClick={() => navigate('/alerts')}
              className="relative rounded-md border border-charcoal-700 bg-charcoal-850 p-2 text-slate-300 transition-colors hover:text-gold-400"
              aria-label="View alerts"
            >
              <Bell className="h-4 w-4" />
              {openAlertCount > 0 && (
                <span className="absolute -top-1 -right-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-red-500 px-1 text-[10px] font-bold text-white">
                  {openAlertCount}
                </span>
              )}
            </button>

            <ThemeToggle />

            <div className="relative border-l border-charcoal-700 pl-3">
              <button
                type="button"
                onClick={() => setProfileOpen((open) => !open)}
                className="flex items-center gap-2 rounded-md px-1.5 py-1 text-left transition-colors hover:bg-charcoal-800"
                aria-expanded={profileOpen}
                aria-haspopup="menu"
                aria-label="Open profile menu"
              >
                <span className="flex h-8 w-8 items-center justify-center rounded-md border border-gold-500/30 bg-gold-500/10 text-xs font-semibold text-gold-400">
                  {user?.full_name
                    ?.split(/\s+/)
                    .map((part) => part[0])
                    .slice(0, 2)
                    .join('')}
                </span>
                <span className="hidden max-w-48 sm:block">
                  <span className="block truncate text-xs font-medium text-limestone">
                    {user?.full_name}
                  </span>
                  <span className="block text-[11px] text-cement">{user?.role}</span>
                </span>
                <ChevronDown className="hidden h-3.5 w-3.5 text-cement sm:block" />
              </button>
              {profileOpen && (
                <div
                  role="menu"
                  aria-label="Profile actions"
                  className="absolute right-0 top-full z-50 mt-2 w-60 rounded-md border border-charcoal-600 bg-charcoal-900 p-2 shadow-xl"
                >
                  <div className="border-b border-charcoal-700 px-3 py-2">
                    <p className="truncate text-sm font-medium text-limestone">{user?.full_name}</p>
                    <p className="mt-0.5 text-xs text-cement">{user?.role}</p>
                  </div>
                  <Link
                    to="/settings"
                    role="menuitem"
                    onClick={() => setProfileOpen(false)}
                    className="mt-1 flex items-center gap-2 rounded px-3 py-2 text-sm text-slate-200 hover:bg-charcoal-800"
                  >
                    <Settings className="h-4 w-4 text-cement" />
                    Profile &amp; settings
                  </Link>
                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      void logout()
                        .catch(() => {
                          pushToast(
                            'Signed out locally; server revocation could not be confirmed.',
                            'error',
                          );
                        })
                        .finally(() => navigate('/login'));
                    }}
                    className="flex w-full items-center gap-2 rounded px-3 py-2 text-sm text-critical-400 hover:bg-critical-500/10"
                  >
                    <LogOut className="h-4 w-4" />
                    Sign out
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 xl:p-7">
          <nav
            aria-label="Breadcrumb"
            className="mb-4 flex items-center gap-2 text-[10px] font-semibold uppercase tracking-[0.12em] text-cement"
          >
            <Factory aria-hidden="true" className="h-3.5 w-3.5 text-gold-500" />
            <span>Plant</span>
            <ChevronRight aria-hidden="true" className="h-3 w-3" />
            <span>{activePage}</span>
            {equipmentId && (
              <>
                <ChevronRight aria-hidden="true" className="h-3 w-3" />
                <span className="max-w-40 truncate text-slate-300">{equipmentId}</span>
              </>
            )}
          </nav>
          <Outlet />
        </main>
      </div>
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  BrainCircuit,
  Calculator,
  FileSpreadsheet,
  LayoutDashboard,
  Lightbulb,
  Menu,
  ShieldCheck,
  Users,
  X,
} from 'lucide-react';
import { api } from '../services/api';

const NAV_ITEMS = [
  { to: '/', label: 'Overview', icon: LayoutDashboard },
  { to: '/analytics', label: 'Customer Analytics', icon: BarChart3 },
  { to: '/predict', label: 'AI Churn Prediction', icon: BrainCircuit },
  { to: '/batch', label: 'Batch Prediction', icon: FileSpreadsheet },
  { to: '/customers', label: 'Customer Explorer', icon: Users },
  { to: '/simulator', label: 'Retention Simulator', icon: Calculator },
  { to: '/models', label: 'Model Performance', icon: Activity },
  { to: '/insights', label: 'Business Insights', icon: Lightbulb },
];

export function AppLayout({ children }: { children: React.ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [apiOnline, setApiOnline] = useState<boolean | null>(null);

  useEffect(() => {
    api
      .health()
      .then((res) => setApiOnline(res.status === 'healthy' && res.model_loaded))
      .catch(() => setApiOnline(false));
  }, []);

  const SidebarContent = (
    <div className="flex h-full flex-col justify-between bg-[#0A0E1A] px-3.5 py-5 text-slate-200">
      <div className="flex min-h-0 flex-1 flex-col">
        {/* Brand Header */}
        <div className="mb-6 flex items-center gap-3 px-2">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-600 shadow-sm">
            <ShieldCheck className="h-5 w-5 text-white" />
          </div>
          <div>
            <div className="text-base font-bold tracking-tight text-white">ChurnIQ</div>
            <div className="text-[11px] text-slate-400">Customer Intelligence</div>
          </div>
        </div>

        {/* Scrollable Navigation */}
        <nav className="flex-1 space-y-1 overflow-y-auto pr-1">
          {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              onClick={() => setMobileOpen(false)}
              className={({ isActive }) =>
                `flex items-center gap-3 rounded-xl px-3.5 py-2.5 text-sm transition-colors ${
                  isActive
                    ? 'bg-[#162038] font-semibold text-white'
                    : 'font-medium text-slate-300/80 hover:bg-white/5 hover:text-white'
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Icon
                    className={`h-4 w-4 shrink-0 ${
                      isActive ? 'text-blue-400' : 'text-slate-400'
                    }`}
                  />
                  <span>{label}</span>
                </>
              )}
            </NavLink>
          ))}
        </nav>
      </div>

      {/* Pinned Bottom Context Card */}
      <div className="mt-4 rounded-xl border border-slate-800 bg-[#111729] p-3.5">
        <div className="flex items-center justify-between">
          <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400">
            ACTIVE MODEL
          </span>
          <span
            className={`inline-flex items-center gap-1.5 text-[11px] font-medium ${
              apiOnline === true
                ? 'text-emerald-400'
                : apiOnline === false
                ? 'text-rose-400'
                : 'text-slate-400'
            }`}
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                apiOnline === true
                  ? 'bg-emerald-400'
                  : apiOnline === false
                  ? 'bg-rose-400'
                  : 'bg-slate-500 animate-pulse'
              }`}
            />
            {apiOnline === true ? 'Online' : apiOnline === false ? 'Offline' : 'Checking'}
          </span>
        </div>
        <div className="mt-1 text-sm font-bold text-white">Tuned Random Forest</div>
        <p className="mt-0.5 text-[11px] text-slate-400">7,043 subscribers · 19 features</p>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#F8F9FB] text-gray-900">
      {/* Desktop Fixed Sidebar */}
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 lg:block">
        {SidebarContent}
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-60">{SidebarContent}</div>
          <div
            className="flex-1 bg-black/40 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
          />
        </div>
      )}

      {/* Light Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-gray-200 bg-white/90 px-4 backdrop-blur-md lg:px-8">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              className="rounded-lg border border-gray-200 bg-white p-1.5 text-gray-700 shadow-sm lg:hidden"
              aria-label="Toggle Menu"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <span className="text-xs font-semibold uppercase tracking-wider text-gray-500">
              Telecom Retention &amp; Revenue Intelligence
            </span>
          </div>
          <div className="flex items-center gap-2.5 text-xs text-gray-500">
            <span className="hidden sm:inline">IBM Telco Dataset</span>
            <span className="rounded-lg border border-gray-200 bg-gray-50 px-2.5 py-1 font-medium text-gray-700">
              v1.0
            </span>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-8">{children}</main>
      </div>
    </div>
  );
}

import React, { useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Bot,
  BrainCircuit,
  Compass,
  Database,
  FileCheck2,
  FileDown,
  GraduationCap,
  Home,
  KeyRound,
  Layers,
  LayoutDashboard,
  LogOut,
  MapPin,
  Menu,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  X,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { KaushalLogo } from './Logo';

interface NavItem {
  to: string;
  label: string;
  icon: React.ComponentType<{ className?: string }>;
  badge?: string;
}

const DEMO_ROLES = [
  { label: 'Super Admin', email: 'admin@kaushalvision.in', role: 'super_admin' },
  { label: 'Gov / Policy Analyst', email: 'policy@kaushalvision.in', role: 'gov_analyst' },
  { label: 'Industry / Employer', email: 'employer@kaushalvision.in', role: 'employer' },
  { label: 'Training Institute', email: 'institute@kaushalvision.in', role: 'training_institute' },
  { label: 'Student / Job Seeker', email: 'student@kaushalvision.in', role: 'student' },
];

const NAV_GROUPS: { group: string; items: NavItem[] }[] = [
  {
    group: 'Portal & Access',
    items: [
      { to: '/', label: 'Landing Page', icon: Home },
      { to: '/auth', label: 'Login / Register', icon: KeyRound },
    ],
  },
  {
    group: 'Intelligence Command',
    items: [
      { to: '/dashboard', label: 'Executive Dashboard', icon: LayoutDashboard },
      { to: '/india-map', label: 'India Intelligence Map', icon: MapPin },
      { to: '/explorer', label: 'Labour Market Explorer', icon: Compass },
      { to: '/alerts', label: 'Emerging Skills & Alerts', icon: AlertTriangle },
    ],
  },
  {
    group: 'AI / ML Engines',
    items: [
      { to: '/forecasting', label: 'Future Demand Forecast', icon: TrendingUp },
      { to: '/skill-gap', label: 'Skill Gap Analysis', icon: BarChart3 },
      { to: '/nlp-extractor', label: 'NLP Skill Extractor', icon: Sparkles },
      { to: '/explainable-ai', label: 'Explainable AI (XAI)', icon: BrainCircuit },
    ],
  },
  {
    group: 'Training & Operations',
    items: [
      { to: '/training-recommendations', label: 'Training Recommendations', icon: GraduationCap },
      { to: '/capacity-optimizer', label: 'Capacity Optimizer', icon: Layers },
      { to: '/data-management', label: 'Job Data Management', icon: Database },
      { to: '/document-ocr', label: 'Document OCR & Verify', icon: FileCheck2 },
    ],
  },
  {
    group: 'Assistant & Governance',
    items: [
      { to: '/assistant', label: 'Kaushal AI Assistant', icon: Bot },
      { to: '/reports', label: 'Reports (PDF & CSV)', icon: FileDown },
      { to: '/admin', label: 'Admin Panel', icon: ShieldCheck, badge: 'RBAC' },
    ],
  },
];

export const AppShell: React.FC = () => {
  const { user, login, logout } = useAuth();
  const navigate = useNavigate();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [switchingRole, setSwitchingRole] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/auth');
  };

  const handleQuickRoleSwitch = async (email: string) => {
    if (!email) return;
    setSwitchingRole(true);
    try {
      await login(email, 'Kaushal@2026');
    } catch {
      // ignore
    } finally {
      setSwitchingRole(false);
    }
  };

  const renderNav = (onSelect?: () => void) => (
    <div className="flex flex-1 flex-col gap-5 overflow-y-auto px-3 py-4">
      {NAV_GROUPS.map((grp) => (
        <div key={grp.group}>
          <div className="mb-1.5 px-3 text-[10px] font-bold uppercase tracking-widest text-slate-500">
            {grp.group}
          </div>
          <div className="space-y-1">
            {grp.items.map((item) => {
              const Icon = item.icon;
              return (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.to === '/'}
                  onClick={onSelect}
                  className={({ isActive }) =>
                    `flex items-center justify-between gap-2 rounded-xl px-3 py-2 text-sm font-medium transition ${
                      isActive
                        ? 'bg-gradient-to-r from-blue-600/30 to-cyan-500/20 text-cyan-300 border border-cyan-400/30 shadow-sm'
                        : 'text-slate-300 hover:bg-slate-800/60 hover:text-white border border-transparent'
                    }`
                  }
                >
                  <span className="flex items-center gap-2.5 min-w-0">
                    <Icon className="h-4 w-4 shrink-0" />
                    <span className="truncate">{item.label}</span>
                  </span>
                  {item.badge && (
                    <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[9px] font-bold text-cyan-300">
                      {item.badge}
                    </span>
                  )}
                </NavLink>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );

  return (
    <div className="min-h-screen bg-[#050B18] kv-grid-bg text-slate-100 flex">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:flex lg:w-64 lg:flex-col lg:fixed lg:inset-y-0 border-r border-slate-800/80 bg-[#060F22]/95 backdrop-blur-xl z-30">
        <div className="flex h-16 items-center justify-between px-4 border-b border-slate-800/80">
          <Link to="/">
            <KaushalLogo />
          </Link>
        </div>
        {renderNav()}
        <div className="border-t border-slate-800/80 p-3">
          {user ? (
            <div className="rounded-xl bg-slate-900/70 border border-slate-800 p-3">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold text-white">{user.full_name}</div>
                  <div className="truncate text-[11px] text-cyan-400">{user.role_display_name}</div>
                </div>
                <button
                  onClick={handleLogout}
                  title="Log out"
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-rose-400 transition"
                >
                  <LogOut className="h-4 w-4" />
                </button>
              </div>
            </div>
          ) : (
            <Link to="/auth" className="kv-btn-primary w-full text-xs">
              Sign In / Switch Role
            </Link>
          )}
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-black/70 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <div className="relative flex w-72 max-w-[85vw] flex-col bg-[#060F22] border-r border-slate-800 z-10">
            <div className="flex h-16 items-center justify-between px-4 border-b border-slate-800">
              <KaushalLogo />
              <button onClick={() => setMobileOpen(false)} className="p-1.5 text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderNav(() => setMobileOpen(false))}
          </div>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-1 lg:pl-64 flex flex-col min-w-0">
        <header className="sticky top-0 z-20 flex h-16 items-center justify-between gap-4 border-b border-slate-800/80 bg-[#060F22]/85 backdrop-blur-xl px-4 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden rounded-xl border border-slate-700 bg-slate-900 p-2 text-slate-300"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="hidden sm:flex items-center gap-2 rounded-full border border-cyan-500/25 bg-cyan-500/10 px-3 py-1 text-xs font-medium text-cyan-300">
              <Activity className="h-3.5 w-3.5 animate-pulse" />
              <span>India Workforce Intelligence • Gujarat Featured Cluster</span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <select
              aria-label="Quick Role Switcher"
              disabled={switchingRole}
              value={DEMO_ROLES.find((r) => r.role === user?.role_name)?.email || ''}
              onChange={(e) => handleQuickRoleSwitch(e.target.value)}
              className="rounded-xl border border-slate-700/80 bg-[#071124] px-2.5 py-1.5 text-xs text-slate-200 focus:border-cyan-400 focus:outline-none"
            >
              <option value="" disabled>
                {user ? `Role: ${user.role_display_name}` : 'Switch Demo Role...'}
              </option>
              {DEMO_ROLES.map((r) => (
                <option key={r.email} value={r.email}>
                  {r.label}
                </option>
              ))}
            </select>
            <Link
              to="/assistant"
              className="hidden sm:inline-flex items-center gap-1.5 rounded-xl border border-blue-500/30 bg-blue-600/15 px-3 py-1.5 text-xs font-semibold text-blue-300 hover:bg-blue-600/25 transition"
            >
              <Bot className="h-3.5 w-3.5 text-cyan-400" />
              Ask Kaushal AI
            </Link>
            {!user && (
              <Link to="/auth" className="kv-btn-primary py-1.5 px-3 text-xs">
                Login
              </Link>
            )}
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
};

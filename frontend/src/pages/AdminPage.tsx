import React, { useEffect, useState } from 'react';
import { Activity, Cpu, Database, Lock, ShieldCheck, Users } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';

export const AdminPage: React.FC = () => {
  const { user, login } = useAuth();
  const [data, setData] = useState<any>(null);
  const [error, setError] = useState('');
  const [tab, setTab] = useState<'users' | 'sources' | 'models' | 'logs'>('users');
  const [msg, setMsg] = useState('');
  const [signingIn, setSigningIn] = useState(false);

  const load = () => {
    setError('');
    apiRequest('/tools/admin/overview')
      .then(setData)
      .catch((e) => setError(e.message));
  };

  useEffect(() => {
    if (user?.role_name === 'super_admin') {
      load();
    }
  }, [user?.role_name]);

  const handleQuickSuperAdmin = async () => {
    setSigningIn(true);
    setError('');
    try {
      await login('admin@kaushalvision.in', 'Kaushal@2026');
    } catch (e: any) {
      setError(e.message);
    } finally {
      setSigningIn(false);
    }
  };

  const updateUserRole = async (userId: number, roleName: string, isActive: boolean) => {
    setMsg('');
    try {
      await apiRequest(`/tools/admin/users/${userId}`, {
        method: 'PUT',
        body: JSON.stringify({ role_name: roleName, is_active: isActive }),
      });
      setMsg(`Updated user #${userId}.`);
      load();
    } catch (e: any) {
      setError(e.message);
    }
  };

  if (user?.role_name !== 'super_admin') {
    return (
      <div className="kv-card p-8 text-center space-y-4 border-rose-500/30 max-w-xl mx-auto">
        <Lock className="h-8 w-8 text-rose-400 mx-auto" />
        <h2 className="font-display text-xl font-bold text-white">Super Admin Access Required</h2>
        <p className="text-xs text-slate-400">
          Your active role ({user?.role_display_name || 'Guest'}) cannot access governance, RBAC, or audit logs. Sign in as Super Admin to manage the platform.
        </p>
        {error && <div className="text-xs text-rose-300">{error}</div>}
        <button onClick={handleQuickSuperAdmin} disabled={signingIn} className="kv-btn-primary mx-auto">
          <ShieldCheck className="h-4 w-4" />
          {signingIn ? 'Signing in...' : 'One-Click Sign In as Super Admin'}
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-cyan-400" /> System Administration & Governance
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Manage users, 5-role RBAC permissions, national data sources (NCS, PLFS, e-Shram, SIDH, NQR), AI model telemetry, and security logs.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          {([
            ['users', 'Users & Roles'],
            ['sources', 'Data Sources'],
            ['models', 'AI Model Monitor'],
            ['logs', 'Audit & Security'],
          ] as const).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setTab(key)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                tab === key ? 'bg-blue-600 text-white' : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="rounded-xl bg-rose-500/10 border border-rose-500/40 p-3 text-xs text-rose-200">{error}</div>}
      {msg && <div className="rounded-xl bg-emerald-500/10 border border-emerald-500/40 p-3 text-xs text-emerald-200">{msg}</div>}

      {data && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400 flex justify-between">Registered Users <Users className="h-4 w-4 text-cyan-400" /></div>
              <div className="font-display text-2xl font-bold text-white mt-1">{data.system_metrics.total_users}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400 flex justify-between">Job Dataset Records <Database className="h-4 w-4 text-blue-400" /></div>
              <div className="font-display text-2xl font-bold text-white mt-1">{data.system_metrics.total_job_records}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400 flex justify-between">Logged ML Runs <Cpu className="h-4 w-4 text-emerald-400" /></div>
              <div className="font-display text-2xl font-bold text-cyan-300 mt-1">{data.system_metrics.total_forecasts_logged}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400 flex justify-between">Security Posture <Activity className="h-4 w-4 text-emerald-400" /></div>
              <div className="text-xs font-semibold text-emerald-300 mt-2">{data.system_metrics.security_mode}</div>
            </div>
          </div>

          {tab === 'users' && (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
              <div className="lg:col-span-8 kv-card p-5 overflow-x-auto">
                <h2 className="font-display text-base font-bold text-white mb-3">User & Role Assignment</h2>
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-800 text-slate-400">
                    <tr>
                      <th className="py-2 pr-3">User</th>
                      <th className="py-2 pr-3">Organization / Region</th>
                      <th className="py-2 pr-3">Role</th>
                      <th className="py-2">Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {data.users.map((u: any) => (
                      <tr key={u.id}>
                        <td className="py-2.5 pr-3">
                          <div className="font-semibold text-white">{u.full_name}</div>
                          <div className="text-[11px] text-slate-400">{u.email}</div>
                        </td>
                        <td className="py-2.5 pr-3 text-slate-300">{u.organization || '—'} ({u.district})</td>
                        <td className="py-2.5 pr-3">
                          <select
                            value={u.role_name}
                            onChange={(e) => updateUserRole(u.id, e.target.value, u.is_active)}
                            className="kv-input py-1 px-2 text-xs w-44"
                          >
                            {data.roles.map((r: any) => (
                              <option key={r.name} value={r.name}>{r.display_name}</option>
                            ))}
                          </select>
                        </td>
                        <td className="py-2.5">
                          <button
                            onClick={() => updateUserRole(u.id, u.role_name, !u.is_active)}
                            className={`rounded-lg px-2.5 py-1 text-[10px] font-bold uppercase ${
                              u.is_active ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'
                            }`}
                          >
                            {u.is_active ? 'Active' : 'Disabled'}
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="lg:col-span-4 kv-card p-5 space-y-3">
                <h2 className="font-display text-base font-bold text-white">RBAC Role Matrix</h2>
                {data.roles.map((r: any) => (
                  <div key={r.id} className="rounded-xl bg-[#071124] border border-slate-800 p-3">
                    <div className="text-xs font-bold text-cyan-300">{r.display_name}</div>
                    <div className="text-[11px] text-slate-400 mt-0.5">{r.description}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {tab === 'sources' && (
            <div className="kv-card p-5 space-y-3">
              <h2 className="font-display text-base font-bold text-white">National Data Source Integrations & Provenance</h2>
              <p className="text-xs text-slate-400">
                External government portals require official API onboarding/MoU; active local datasets are transparently tagged as Sample / Demo Mirror.
              </p>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {data.data_sources.map((ds: any) => (
                  <div key={ds.id} className="rounded-xl bg-[#071124] border border-slate-800 p-4 space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white text-sm">{ds.name}</span>
                      <span className="rounded bg-amber-500/20 px-2 py-0.5 text-[10px] font-bold text-amber-300 uppercase">
                        {ds.source_type}
                      </span>
                    </div>
                    <div className="text-xs text-cyan-300">{ds.provider}</div>
                    <div className="text-xs text-slate-300"><strong>API Status:</strong> {ds.api_status}</div>
                    <div className="text-[11px] text-slate-400"><strong>License:</strong> {ds.license_info}</div>
                    <div className="text-[11px] text-slate-400">{ds.notes}</div>
                  </div>
                ))}
              </div>
            </div>
          )}

          {tab === 'models' && (
            <div className="kv-card p-5 overflow-x-auto">
              <h2 className="font-display text-base font-bold text-white mb-3">AI Model Performance Monitoring</h2>
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Model</th>
                    <th className="py-2 pr-3">Industry & Skill</th>
                    <th className="py-2 pr-3">Horizon</th>
                    <th className="py-2 pr-3">MAE</th>
                    <th className="py-2">RMSE</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {data.model_monitoring.length === 0 ? (
                    <tr><td colSpan={5} className="py-6 text-center text-slate-500">Run a forecast in Future Demand Forecasting to log telemetry.</td></tr>
                  ) : (
                    data.model_monitoring.map((m: any) => (
                      <tr key={m.id}>
                        <td className="py-2 pr-3 font-semibold text-cyan-300">{m.model_name}</td>
                        <td className="py-2 pr-3 text-white">{m.skill_name} ({m.industry})</td>
                        <td className="py-2 pr-3 text-slate-300">{m.horizon_years} Year(s)</td>
                        <td className="py-2 pr-3 font-mono text-slate-300">{m.mae}</td>
                        <td className="py-2 font-mono text-slate-300">{m.rmse}</td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          )}

          {tab === 'logs' && (
            <div className="kv-card p-5 overflow-x-auto">
              <h2 className="font-display text-base font-bold text-white mb-3">Security & Activity Audit Trail</h2>
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="py-2 pr-3">Action</th>
                    <th className="py-2 pr-3">Actor</th>
                    <th className="py-2 pr-3">Resource</th>
                    <th className="py-2 pr-3">Details</th>
                    <th className="py-2">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {data.audit_logs.map((l: any) => (
                    <tr key={l.id}>
                      <td className="py-2 pr-3 font-mono text-cyan-300">{l.action}</td>
                      <td className="py-2 pr-3 text-slate-300">{l.user_email} ({l.role_name})</td>
                      <td className="py-2 pr-3 text-slate-300">{l.resource}</td>
                      <td className="py-2 pr-3 text-slate-400">{l.details}</td>
                      <td className="py-2">
                        <span className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                          l.status === 'success' ? 'bg-emerald-500/20 text-emerald-300' : 'bg-rose-500/20 text-rose-300'
                        }`}>
                          {l.status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </>
      )}
    </div>
  );
};

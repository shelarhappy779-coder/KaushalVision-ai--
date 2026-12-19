import React, { useEffect, useState } from 'react';
import { AlertTriangle, CheckCircle2, Flame } from 'lucide-react';
import { Line, LineChart, ResponsiveContainer } from 'recharts';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';

export const AlertsPage: React.FC = () => {
  const { hasPermission } = useAuth();
  const canResolve = hasPermission('manage_alerts');

  const [alerts, setAlerts] = useState<any[]>([]);
  const [radar, setRadar] = useState<any[]>([]);
  const [severity, setSeverity] = useState('All');

  const load = () => {
    apiRequest(`/intelligence/alerts?severity=${encodeURIComponent(severity)}`)
      .then((d) => {
        setAlerts(d.alerts || []);
        setRadar(d.emerging_skills_radar || []);
      })
      .catch(() => {});
  };

  useEffect(() => {
    load();
  }, [severity]);

  const toggleResolve = async (id: number) => {
    try {
      await apiRequest(`/intelligence/alerts/${id}/toggle-resolve`, { method: 'POST' });
      load();
    } catch {
      // ignore if unauthorized
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Emerging Skill Early Warning System</h1>
          <p className="text-sm text-slate-400 mt-1">
            AI-powered radar detecting rapidly surging skills, critical district shortages, and regional mismatches.
          </p>
        </div>
        <select value={severity} onChange={(e) => setSeverity(e.target.value)} className="kv-input w-44 py-2">
          <option value="All">All Severities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Moderate">Moderate</option>
        </select>
      </div>

      {/* Emerging Skills Velocity Strip */}
      <div className="kv-card p-5">
        <h2 className="font-display text-base font-bold text-white mb-3 flex items-center gap-2">
          <Flame className="h-4 w-4 text-amber-400" /> Emerging Skill Growth Velocity Radar
        </h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {radar.slice(0, 8).map((sk) => (
            <div key={sk.id} className="rounded-xl bg-[#071124] border border-slate-800 p-3.5">
              <div className="flex items-center justify-between gap-2">
                <span className="text-sm font-semibold text-white truncate">{sk.name}</span>
                <span className="text-xs font-bold text-emerald-400 shrink-0">+{sk.growth_velocity_pct}%</span>
              </div>
              <div className="text-[11px] text-slate-400 mt-1">{sk.sector} • NSQF L{sk.nsqf_level}</div>
            </div>
          ))}
        </div>
      </div>

      {/* Alert Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {alerts.map((a) => {
          const spark = (a.trend_data || []).map((val: number, idx: number) => ({ idx, val }));
          return (
            <div
              key={a.id}
              className={`kv-card p-5 border ${
                a.is_resolved
                  ? 'opacity-65 border-slate-800'
                  : a.severity === 'Critical'
                  ? 'border-rose-500/40'
                  : 'border-amber-500/35'
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span
                      className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase ${
                        a.severity === 'Critical'
                          ? 'bg-rose-500/20 text-rose-300'
                          : a.severity === 'High'
                          ? 'bg-amber-500/20 text-amber-300'
                          : 'bg-cyan-500/20 text-cyan-300'
                      }`}
                    >
                      {a.severity}
                    </span>
                    <span className="text-xs text-slate-400">{a.alert_type}</span>
                  </div>
                  <h3 className="font-display text-base font-bold text-white mt-2">{a.title}</h3>
                  <div className="text-xs text-cyan-300 mt-0.5">
                    {a.region_label} • {a.skill_name} ({a.skill_category})
                  </div>
                </div>

                {spark.length > 0 && (
                  <div className="h-14 w-28 shrink-0">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={spark}>
                        <Line type="monotone" dataKey="val" stroke={a.severity === 'Critical' ? '#fb7185' : '#22d3ee'} strokeWidth={2} dot={false} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>

              <div className="mt-3 rounded-xl bg-[#071124] border border-slate-800 p-3 text-xs text-slate-300">
                <strong className="text-white">Recommended Action:</strong> {a.recommended_action}
              </div>

              {canResolve && (
                <div className="mt-3 flex justify-end">
                  <button onClick={() => toggleResolve(a.id)} className="kv-btn-secondary py-1.5 px-3 text-xs">
                    {a.is_resolved ? (
                      <>
                        <AlertTriangle className="h-3.5 w-3.5 text-amber-400" /> Reopen Alert
                      </>
                    ) : (
                      <>
                        <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" /> Mark Actioned
                      </>
                    )}
                  </button>
                </div>
              )}
            </div>
          );
        })}
      </div>
    </div>
  );
};

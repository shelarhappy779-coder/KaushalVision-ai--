import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowUpRight,
  Briefcase,
  Building,
  Cpu,
  GraduationCap,
  TrendingUp,
  Users,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const [data, setData] = useState<any>(null);
  const [filters, setFilters] = useState<any>({ states: [], industries: [] });
  const [stateFilter, setStateFilter] = useState('All');
  const [industryFilter, setIndustryFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/jobs/filters').then(setFilters).catch(() => {});
  }, []);

  useEffect(() => {
    setLoading(true);
    setError('');
    apiRequest(
      `/dashboard/overview?state=${encodeURIComponent(stateFilter)}&industry=${encodeURIComponent(industryFilter)}`
    )
      .then(setData)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [stateFilter, industryFilter]);

  const roleHints: Record<string, { title: string; ctaLabel: string; ctaTo: string }> = {
    super_admin: { title: 'Command Center: Governance, Model Health & National Intelligence', ctaLabel: 'Open Admin Panel', ctaTo: '/admin' },
    gov_analyst: { title: 'Policy View: District Skill Shortages & ITI Expansion Priorities', ctaLabel: 'Capacity Optimizer', ctaTo: '/capacity-optimizer' },
    employer: { title: 'Employer Intelligence: Talent Availability & Emerging Skill Demand', ctaLabel: 'Upload Job Data', ctaTo: '/data-management' },
    training_institute: { title: 'Institute View: High-Priority NSQF Courses & Seat Utilization', ctaLabel: 'Training Recommendations', ctaTo: '/training-recommendations' },
    student: { title: 'Career Compass: Fastest-Growing Skills & Recommended Programs', ctaLabel: 'Ask Kaushal AI', ctaTo: '/assistant' },
  };
  const roleBanner = roleHints[user?.role_name || ''] || {
    title: 'National & Regional Labour Market Intelligence Overview',
    ctaLabel: 'Explore Map',
    ctaTo: '/india-map',
  };

  return (
    <div className="space-y-6">
      {/* Header + Filters */}
      <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
        <div>
          <h1 className="font-display text-2xl sm:text-3xl font-bold text-white">
            Executive Intelligence Dashboard
          </h1>
          <p className="text-sm text-slate-400 mt-1">{roleBanner.title}</p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={stateFilter}
            onChange={(e) => setStateFilter(e.target.value)}
            className="kv-input w-40 py-2"
            aria-label="Filter by state"
          >
            <option value="All">All States</option>
            {(filters.states || []).map((st: string) => (
              <option key={st} value={st}>{st}</option>
            ))}
          </select>
          <select
            value={industryFilter}
            onChange={(e) => setIndustryFilter(e.target.value)}
            className="kv-input w-48 py-2"
            aria-label="Filter by industry"
          >
            <option value="All">All Industries</option>
            {(filters.industries || []).map((ind: string) => (
              <option key={ind} value={ind}>{ind}</option>
            ))}
          </select>
          <Link to={roleBanner.ctaTo} className="kv-btn-primary py-2">
            {roleBanner.ctaLabel} <ArrowUpRight className="h-4 w-4" />
          </Link>
        </div>
      </div>

      {/* Provenance Notice */}
      <div className="rounded-xl border border-cyan-500/25 bg-cyan-950/25 px-4 py-2.5 text-xs text-cyan-200 flex items-center justify-between flex-wrap gap-2">
        <span>
          <strong>Data Provenance:</strong> Values come from the live SQLAlchemy database (labelled regional demonstration & sample datasets; AI predictions marked Simulated).
        </span>
        <Link to="/explainable-ai" className="underline hover:text-white">Inspect Model Lineage →</Link>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-4 text-sm text-rose-200">{error}</div>
      )}

      {loading || !data ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {[1, 2, 3, 4].map((n) => (
            <div key={n} className="kv-card h-28 animate-pulse bg-slate-900/60" />
          ))}
        </div>
      ) : (
        <>
          {/* KPI Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
            <div className="kv-card p-5">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>Total Job Opportunities</span>
                <Briefcase className="h-4 w-4 text-blue-400" />
              </div>
              <div className="mt-2 font-display text-3xl font-bold text-white">
                {data.kpis.total_job_opportunities.toLocaleString()}
              </div>
              <div className="mt-1 text-xs text-slate-400">
                Across {data.kpis.total_job_postings_records} active job postings
              </div>
            </div>

            <div className="kv-card p-5">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>Predicted Job Demand</span>
                <TrendingUp className="h-4 w-4 text-cyan-400" />
              </div>
              <div className="mt-2 font-display text-3xl font-bold text-cyan-300">
                {data.kpis.predicted_job_demand.toLocaleString()}
              </div>
              <div className="mt-1 text-xs text-emerald-400">
                {data.kpis.active_early_warnings} active early-warning alerts
              </div>
            </div>

            <div className="kv-card p-5">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>Available Skilled Workforce</span>
                <Users className="h-4 w-4 text-indigo-400" />
              </div>
              <div className="mt-2 font-display text-3xl font-bold text-white">
                {data.kpis.available_skilled_workforce.toLocaleString()}
              </div>
              <div className="mt-1 text-xs text-slate-400">
                Training capacity: {data.kpis.annual_training_capacity.toLocaleString()} seats/yr
              </div>
            </div>

            <div className="kv-card p-5 border-rose-500/25">
              <div className="flex items-center justify-between text-xs text-slate-400">
                <span>Skill Shortage Index</span>
                <AlertTriangle className="h-4 w-4 text-rose-400" />
              </div>
              <div className="mt-2 font-display text-3xl font-bold text-rose-400">
                {data.kpis.skill_shortage_index}%
              </div>
              <div className="mt-1 text-xs text-slate-300">
                Net Shortage: <strong className="text-white">{data.kpis.net_skill_shortage.toLocaleString()}</strong> roles
              </div>
            </div>
          </div>

          {/* Charts Row 1: Historical + Forecast & Industry Demand */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 kv-card p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-display text-base font-bold text-white">Historical Trends & Near-Term Demand</h2>
                  <p className="text-xs text-slate-400">Monthly job demand vs. estimated skilled workforce supply</p>
                </div>
                <Link to="/forecasting" className="text-xs text-cyan-400 hover:underline">Full 5Y ML Forecast →</Link>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={data.historical_trends}>
                    <defs>
                      <linearGradient id="dashDem" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#06B6D4" stopOpacity={0.45} />
                        <stop offset="95%" stopColor="#06B6D4" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="period" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <Tooltip contentStyle={{ backgroundColor: '#0B162C', borderColor: '#334155', fontSize: 12 }} />
                    <Legend />
                    <Area type="monotone" dataKey="demand" stroke="#22D3EE" fill="url(#dashDem)" strokeWidth={2.2} name="Job Demand" />
                    <Area type="monotone" dataKey="supply" stroke="#3B82F6" fill="transparent" strokeWidth={2} name="Available Supply" />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="lg:col-span-5 kv-card p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="font-display text-base font-bold text-white">Industry Demand vs. Supply</h2>
                  <p className="text-xs text-slate-400">Sector-level demand & talent deficit</p>
                </div>
                <Building className="h-4 w-4 text-cyan-400" />
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.industry_demand.slice(0, 6)} layout="vertical" margin={{ left: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                    <YAxis type="category" dataKey="industry" width={118} stroke="#cbd5e1" fontSize={10} />
                    <Tooltip contentStyle={{ backgroundColor: '#0B162C', borderColor: '#334155', fontSize: 12 }} />
                    <Bar dataKey="demand" fill="#06B6D4" radius={[0, 4, 4, 0]} name="Demand" />
                    <Bar dataKey="supply" fill="#2563EB" radius={[0, 4, 4, 0]} name="Supply" />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>

          {/* Row 2: Emerging Skills + District Skill Gaps + State Intelligence */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Emerging Skills */}
            <div className="lg:col-span-4 kv-card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-display text-base font-bold text-white">Fastest Emerging Skills</h2>
                <Cpu className="h-4 w-4 text-cyan-400" />
              </div>
              <div className="space-y-3">
                {data.emerging_skills.map((sk: any) => (
                  <div key={sk.id} className="rounded-xl bg-[#071124] border border-slate-800 p-3">
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-semibold text-white">{sk.name}</span>
                      <span className="rounded-full bg-emerald-500/15 px-2 py-0.5 text-xs font-bold text-emerald-300">
                        +{sk.growth_velocity_pct}%
                      </span>
                    </div>
                    <div className="mt-1 flex items-center justify-between text-[11px] text-slate-400">
                      <span>{sk.sector}</span>
                      <span>NSQF L{sk.nsqf_level}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* District Skill Gaps */}
            <div className="lg:col-span-4 kv-card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-display text-base font-bold text-white">District-wise Skill Gap</h2>
                <Link to="/skill-gap" className="text-xs text-cyan-400 hover:underline">Full Breakdown →</Link>
              </div>
              <div className="space-y-2.5 max-h-[380px] overflow-y-auto pr-1">
                {data.district_gaps.slice(0, 10).map((d: any) => (
                  <div key={`${d.state}-${d.district}`} className="flex items-center justify-between rounded-xl bg-[#071124] border border-slate-800 px-3.5 py-2.5">
                    <div>
                      <div className="text-sm font-semibold text-white flex items-center gap-1.5">
                        {d.district}
                        {d.is_featured && (
                          <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[9px] font-bold text-cyan-300">GUJARAT</span>
                        )}
                      </div>
                      <div className="text-[11px] text-slate-400">{d.state} • Demand {d.demand.toLocaleString()}</div>
                    </div>
                    <div className="text-right">
                      <div className={`text-sm font-bold ${d.skill_gap > 0 ? 'text-rose-400' : 'text-emerald-400'}`}>
                        {d.skill_gap > 0 ? `-${d.skill_gap.toLocaleString()}` : `+${Math.abs(d.skill_gap).toLocaleString()}`}
                      </div>
                      <div className="text-[10px] text-slate-400">{d.status}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* State-wise Intelligence & Forecast Preview */}
            <div className="lg:col-span-4 kv-card p-5 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between mb-4">
                  <h2 className="font-display text-base font-bold text-white">State-wise Workforce</h2>
                  <GraduationCap className="h-4 w-4 text-blue-400" />
                </div>
                <div className="space-y-2.5">
                  {data.state_intelligence.slice(0, 6).map((st: any) => (
                    <div key={st.state} className="rounded-xl bg-[#071124] border border-slate-800 p-3">
                      <div className="flex justify-between text-xs font-semibold text-white mb-1">
                        <span>{st.state} ({st.districts_tracked} hub{st.districts_tracked > 1 ? 's' : ''})</span>
                        <span className="text-cyan-300">{st.demand.toLocaleString()} demand</span>
                      </div>
                      <div className="h-1.5 w-full rounded-full bg-slate-800 overflow-hidden">
                        <div
                          className="h-full bg-gradient-to-r from-blue-500 to-cyan-400"
                          style={{ width: `${Math.min(100, Math.round((st.supply / Math.max(1, st.demand)) * 100))}%` }}
                        />
                      </div>
                      <div className="mt-1 text-[10px] text-slate-400">
                        Supply coverage: {Math.round((st.supply / Math.max(1, st.demand)) * 100)}% • Gap: {st.gap.toLocaleString()}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
              <Link to="/india-map" className="kv-btn-secondary w-full mt-4 text-xs">
                Open Hyperlocal India Leaflet Map →
              </Link>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { BarChart3, Calculator } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiRequest } from '../lib/api';

export const SkillGapPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [filters, setFilters] = useState<any>({ states: [], industries: [] });
  const [stateVal, setStateVal] = useState('All');
  const [industryVal, setIndustryVal] = useState('All');
  const [catVal, setCatVal] = useState('All');

  // Interactive Formula Calculator
  const [calcDemand, setCalcDemand] = useState(5000);
  const [calcSupply, setCalcSupply] = useState(2000);
  const [calcResult, setCalcResult] = useState<any>(null);

  useEffect(() => {
    apiRequest('/jobs/filters').then(setFilters).catch(() => {});
  }, []);

  useEffect(() => {
    apiRequest(
      `/intelligence/skill-gap?state=${encodeURIComponent(stateVal)}&industry=${encodeURIComponent(industryVal)}&category=${encodeURIComponent(catVal)}`
    )
      .then(setData)
      .catch(() => {});
  }, [stateVal, industryVal, catVal]);

  const runCalc = async (e: React.FormEvent) => {
    e.preventDefault();
    const res = await apiRequest('/intelligence/skill-gap/calculate', {
      method: 'POST',
      body: JSON.stringify({
        predicted_demand: calcDemand,
        estimated_supply: calcSupply,
        region: stateVal === 'All' ? 'Gujarat - Ahmedabad' : stateVal,
        skill_or_role: industryVal === 'All' ? 'Solar Installation Technician' : industryVal,
      }),
    });
    setCalcResult(res);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Skill Gap Analysis Engine</h1>
          <p className="text-sm text-slate-400 mt-1">
            Formula: <code className="text-cyan-300 font-semibold">Skill Gap = Predicted Demand − Estimated Available Workforce</code>
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select value={stateVal} onChange={(e) => setStateVal(e.target.value)} className="kv-input w-36 py-2">
            <option value="All">All States</option>
            {(filters.states || []).map((s: string) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={industryVal} onChange={(e) => setIndustryVal(e.target.value)} className="kv-input w-44 py-2">
            <option value="All">All Industries</option>
            {(filters.industries || []).map((i: string) => <option key={i} value={i}>{i}</option>)}
          </select>
          <select value={catVal} onChange={(e) => setCatVal(e.target.value)} className="kv-input w-36 py-2">
            <option value="All">All Categories</option>
            {['Green', 'Technical', 'Digital', 'Manufacturing', 'Safety'].map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
        </div>
      </div>

      {data && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">Total Predicted Demand</div>
              <div className="font-display text-2xl font-bold text-white mt-1">{data.summary.total_predicted_demand.toLocaleString()}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">Estimated Available Workforce</div>
              <div className="font-display text-2xl font-bold text-cyan-300 mt-1">{data.summary.total_available_supply.toLocaleString()}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">Net Skill Gap</div>
              <div className="font-display text-2xl font-bold text-rose-400 mt-1">{data.summary.net_skill_gap.toLocaleString()}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">Segment Classification</div>
              <div className="text-xs font-semibold text-slate-200 mt-2 flex gap-3">
                <span className="text-rose-400">{data.summary.shortage_segments} Shortages</span>
                <span className="text-emerald-400">{data.summary.surplus_segments} Surpluses</span>
              </div>
            </div>
          </div>

          {/* Chart + Interactive Calculator */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-7 kv-card p-5">
              <h2 className="font-display text-base font-bold text-white mb-4 flex items-center gap-2">
                <BarChart3 className="h-4 w-4 text-cyan-400" /> Demand vs. Supply by Skill Category
              </h2>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.by_category}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="category" stroke="#94a3b8" fontSize={11} />
                    <YAxis stroke="#94a3b8" fontSize={11} />
                    <Tooltip contentStyle={{ backgroundColor: '#0B162C', borderColor: '#334155', fontSize: 12 }} />
                    <Legend />
                    <Bar dataKey="demand" fill="#06B6D4" name="Predicted Demand" radius={[4, 4, 0, 0]} />
                    <Bar dataKey="supply" fill="#2563EB" name="Available Supply" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <form onSubmit={runCalc} className="lg:col-span-5 kv-card p-5 space-y-4">
              <h2 className="font-display text-base font-bold text-white flex items-center gap-2">
                <Calculator className="h-4 w-4 text-cyan-400" /> Scenario Gap Simulator
              </h2>
              <p className="text-xs text-slate-400">
                Test custom demand & supply projections (Positive = Shortage, Negative = Surplus, Zero = Balanced).
              </p>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Predicted Demand</label>
                  <input type="number" min={0} value={calcDemand} onChange={(e) => setCalcDemand(Number(e.target.value))} className="kv-input" />
                </div>
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Estimated Supply</label>
                  <input type="number" min={0} value={calcSupply} onChange={(e) => setCalcSupply(Number(e.target.value))} className="kv-input" />
                </div>
              </div>
              <button type="submit" className="kv-btn-primary w-full">Compute Skill Gap</button>
              {calcResult && (
                <div className="rounded-xl border border-cyan-500/30 bg-[#071124] p-3.5 text-xs space-y-1">
                  <div className="font-mono text-slate-300">{calcResult.formula_applied}</div>
                  <div className="text-base font-bold text-white">
                    {calcResult.classification}:{' '}
                    <span className={calcResult.skill_gap > 0 ? 'text-rose-400' : 'text-emerald-400'}>
                      {Math.abs(calcResult.skill_gap).toLocaleString()}
                    </span>{' '}
                    <span className="text-xs font-normal text-slate-400">({calcResult.severity})</span>
                  </div>
                </div>
              )}
            </form>
          </div>

          {/* Detailed Table */}
          <div className="kv-card p-5 overflow-x-auto">
            <h2 className="font-display text-base font-bold text-white mb-3">
              Granular District, Industry & Role Skill Gaps
            </h2>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Region</th>
                  <th className="py-2 pr-3">Industry & Role</th>
                  <th className="py-2 pr-3">Skill (Category)</th>
                  <th className="py-2 pr-3">Demand</th>
                  <th className="py-2 pr-3">Supply</th>
                  <th className="py-2 pr-3">Skill Gap</th>
                  <th className="py-2">Classification</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {data.records.map((r: any) => (
                  <tr key={r.id} className="hover:bg-slate-900/50">
                    <td className="py-2.5 pr-3 text-white font-medium">{r.district}, {r.state}</td>
                    <td className="py-2.5 pr-3">
                      <div className="text-slate-200">{r.job_role}</div>
                      <div className="text-[11px] text-slate-400">{r.industry}</div>
                    </td>
                    <td className="py-2.5 pr-3 text-cyan-300">{r.skill_name} <span className="text-slate-500">({r.skill_category})</span></td>
                    <td className="py-2.5 pr-3 text-slate-200">{r.predicted_demand.toLocaleString()}</td>
                    <td className="py-2.5 pr-3 text-slate-300">{r.available_supply.toLocaleString()}</td>
                    <td className={`py-2.5 pr-3 font-bold ${r.skill_gap > 0 ? 'text-rose-400' : r.skill_gap < 0 ? 'text-emerald-400' : 'text-slate-300'}`}>
                      {r.skill_gap > 0 ? `+${r.skill_gap.toLocaleString()} shortage` : r.skill_gap < 0 ? `${Math.abs(r.skill_gap).toLocaleString()} surplus` : '0'}
                    </td>
                    <td className="py-2.5">
                      <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                        r.severity === 'Critical' ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                        : r.severity === 'High' ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                        : r.severity === 'Surplus' ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                        : 'bg-blue-500/20 text-blue-300'
                      }`}>
                        {r.severity}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
};

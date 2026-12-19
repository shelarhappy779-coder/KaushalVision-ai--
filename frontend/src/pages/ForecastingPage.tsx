import React, { useEffect, useState } from 'react';
import { BrainCircuit, Play, TrendingUp } from 'lucide-react';
import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiRequest } from '../lib/api';
import { ForecastResponse } from '../types';

export const ForecastingPage: React.FC = () => {
  const [filters, setFilters] = useState<any>({ states: [], locations: [], industries: [], skills: [] });
  const [stateVal, setStateVal] = useState('Gujarat');
  const [districtVal, setDistrictVal] = useState('Ahmedabad');
  const [industryVal, setIndustryVal] = useState('Renewable Energy');
  const [skillVal, setSkillVal] = useState('Solar Installation');
  const [horizon, setHorizon] = useState<1 | 3 | 5>(3);
  const [data, setData] = useState<ForecastResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/jobs/filters').then(setFilters).catch(() => {});
    runForecast(3);
  }, []);

  const runForecast = async (h: 1 | 3 | 5 = horizon) => {
    setLoading(true);
    setError('');
    try {
      const res = await apiRequest<ForecastResponse>('/intelligence/forecast', {
        method: 'POST',
        body: JSON.stringify({
          state: stateVal,
          district: districtVal,
          industry: industryVal,
          skill_name: skillVal,
          horizon_years: h,
        }),
      });
      setData(res);
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const districtOptions = (filters.locations || []).filter(
    (l: any) => stateVal === 'All' || l.state === stateVal
  );

  // Merge historical + forecast points for unified chart
  const chartSeries = data
    ? [
        ...data.historical_series.slice(-12).map((h) => ({
          period: h.period,
          actual_demand: h.actual_demand,
          predicted_demand: null,
          ci_range: null,
        })),
        ...data.forecast_series
          .filter((_, idx) => idx % (horizon === 1 ? 1 : horizon === 3 ? 3 : 6) === 0 || idx === data.forecast_series.length - 1)
          .map((f) => ({
            period: f.period,
            actual_demand: null,
            predicted_demand: f.predicted_demand,
            ci_lower: f.ci_lower,
            ci_upper: f.ci_upper,
          })),
      ]
    : [];

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">AI Future Job Demand Forecasting</h1>
        <p className="text-sm text-slate-400 mt-1">
          Multi-model ML engine comparing Linear Regression, Random Forest, XGBoost, and ARIMA on held-out validation windows.
        </p>
      </div>

      {/* Controls */}
      <div className="kv-card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3 items-end">
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">State</label>
          <select value={stateVal} onChange={(e) => { setStateVal(e.target.value); setDistrictVal('All'); }} className="kv-input py-2">
            <option value="All">All India</option>
            {(filters.states || []).map((st: string) => <option key={st} value={st}>{st}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">District</label>
          <select value={districtVal} onChange={(e) => setDistrictVal(e.target.value)} className="kv-input py-2">
            <option value="All">All Districts</option>
            {districtOptions.map((l: any) => <option key={l.id} value={l.district}>{l.district}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">Industry</label>
          <select value={industryVal} onChange={(e) => setIndustryVal(e.target.value)} className="kv-input py-2">
            <option value="All">All Industries</option>
            {(filters.industries || []).map((i: string) => <option key={i} value={i}>{i}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">Skill</label>
          <select value={skillVal} onChange={(e) => setSkillVal(e.target.value)} className="kv-input py-2">
            <option value="All">All Skills</option>
            {(filters.skills || []).map((s: string) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">Horizon</label>
          <div className="grid grid-cols-3 gap-1 bg-[#071124] p-1 rounded-xl border border-slate-700/70">
            {([1, 3, 5] as const).map((yr) => (
              <button
                key={yr}
                type="button"
                onClick={() => setHorizon(yr)}
                className={`rounded-lg py-1.5 text-xs font-bold transition ${
                  horizon === yr ? 'bg-cyan-500 text-slate-950' : 'text-slate-300 hover:text-white'
                }`}
              >
                {yr}Y
              </button>
            ))}
          </div>
        </div>
        <button onClick={() => runForecast(horizon)} disabled={loading} className="kv-btn-primary py-2.5">
          <Play className="h-4 w-4" /> {loading ? 'Training...' : 'Run Forecast'}
        </button>
      </div>

      {error && <div className="rounded-xl bg-rose-500/10 border border-rose-500/40 p-3 text-xs text-rose-200">{error}</div>}

      {data && (
        <>
          <div className="rounded-xl border border-amber-400/30 bg-amber-500/10 px-4 py-2 text-xs text-amber-200 flex items-center justify-between flex-wrap gap-2">
            <span><strong>{data.provenance_label}</strong> • Scope: {data.scope}</span>
            <span>Best Validation Model: <strong className="text-white">{data.best_model}</strong></span>
          </div>

          {/* Summary KPIs */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">Current Monthly Baseline</div>
              <div className="font-display text-2xl font-bold text-white mt-1">{data.current_demand.toLocaleString()}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">Predicted ({data.horizon_years}Y Horizon)</div>
              <div className="font-display text-2xl font-bold text-cyan-300 mt-1">{data.predicted_demand.toLocaleString()}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">Projected Growth & Trend</div>
              <div className="font-display text-2xl font-bold text-emerald-400 mt-1">
                {data.growth_pct >= 0 ? `+${data.growth_pct}%` : `${data.growth_pct}%`} ({data.trend})
              </div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">80% Confidence Interval</div>
              <div className="font-display text-xl font-bold text-blue-300 mt-1">
                {data.ci_lower.toLocaleString()} – {data.ci_upper.toLocaleString()}
              </div>
            </div>
          </div>

          {/* Forecast Chart */}
          <div className="kv-card p-5">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="font-display text-base font-bold text-white flex items-center gap-2">
                  <TrendingUp className="h-4 w-4 text-cyan-400" /> Historical Demand & {data.horizon_years}-Year ML Trajectory
                </h2>
                <p className="text-xs text-slate-400">{data.explanation.historical_window}</p>
              </div>
            </div>
            <div className="h-80">
              <ResponsiveContainer width="100%" height="100%">
                <ComposedChart data={chartSeries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="period" stroke="#94a3b8" fontSize={11} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#0B162C', borderColor: '#334155', fontSize: 12 }} />
                  <Legend />
                  <Area type="monotone" dataKey="ci_upper" stroke="none" fill="#06B6D4" fillOpacity={0.14} name="Upper CI" />
                  <Area type="monotone" dataKey="ci_lower" stroke="none" fill="#050B18" fillOpacity={1} name="Lower CI" />
                  <Line type="monotone" dataKey="actual_demand" stroke="#3B82F6" strokeWidth={2.5} dot={{ r: 2 }} name="Historical Actual" />
                  <Line type="monotone" dataKey="predicted_demand" stroke="#22D3EE" strokeDasharray="5 5" strokeWidth={2.5} name={`${data.best_model} Forecast`} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Model Comparison & XAI */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            <div className="lg:col-span-6 kv-card p-5 overflow-x-auto">
              <h2 className="font-display text-base font-bold text-white mb-3">
                Model Evaluation Comparison (Held-Out Validation)
              </h2>
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="py-2">Model</th>
                    <th className="py-2">MAE</th>
                    <th className="py-2">RMSE</th>
                    <th className="py-2">{data.horizon_years}Y Forecast</th>
                    <th className="py-2">Growth</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {data.model_comparison.map((m) => (
                    <tr key={m.model_name} className={m.model_name === data.best_model ? 'bg-cyan-500/10' : ''}>
                      <td className="py-2.5 font-semibold text-white">
                        {m.model_name}{' '}
                        {m.model_name === data.best_model && (
                          <span className="ml-1 rounded bg-cyan-500/20 px-1.5 py-0.5 text-[10px] text-cyan-300">BEST</span>
                        )}
                      </td>
                      <td className="py-2.5 font-mono text-slate-300">{m.mae}</td>
                      <td className="py-2.5 font-mono text-slate-300">{m.rmse}</td>
                      <td className="py-2.5 font-semibold text-cyan-300">{m.predicted_end_demand.toLocaleString()}</td>
                      <td className="py-2.5 text-emerald-300">{m.growth_pct >= 0 ? `+${m.growth_pct}%` : `${m.growth_pct}%`}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <div className="lg:col-span-6 kv-card p-5 space-y-3">
              <h2 className="font-display text-base font-bold text-white flex items-center gap-2">
                <BrainCircuit className="h-4 w-4 text-cyan-400" /> Forecast Explainability (XAI)
              </h2>
              <p className="text-xs text-slate-300 leading-relaxed">{data.explanation.why}</p>
              <div className="space-y-1.5">
                {data.explanation.influencing_factors.slice(0, 4).map((f) => (
                  <div key={f.factor} className="text-xs">
                    <div className="flex justify-between text-slate-300 mb-0.5">
                      <span>{f.factor}</span>
                      <span className="text-cyan-300 font-semibold">{f.weight_pct}%</span>
                    </div>
                    <div className="h-1.5 rounded-full bg-slate-800 overflow-hidden">
                      <div className="h-full bg-cyan-400" style={{ width: `${Math.min(100, f.weight_pct)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
              <div className="pt-2 border-t border-slate-800 text-[11px] text-slate-400 space-y-1">
                <div><strong>Limitations:</strong> {data.explanation.limitations[0]}</div>
                <div><strong>Source:</strong> {data.explanation.data_source} ({data.explanation.updated_at})</div>
              </div>
            </div>
          </div>
        </>
      )}
    </div>
  );
};

import React, { useEffect, useState } from 'react';
import { GraduationCap, MapPin } from 'lucide-react';
import { apiRequest } from '../lib/api';

export const TrainingRecommendationsPage: React.FC = () => {
  const [items, setItems] = useState<any[]>([]);
  const [filters, setFilters] = useState<any>({ states: [], industries: [] });
  const [stateVal, setStateVal] = useState('All');
  const [sectorVal, setSectorVal] = useState('All');

  useEffect(() => {
    apiRequest('/jobs/filters').then(setFilters).catch(() => {});
  }, []);

  useEffect(() => {
    apiRequest(`/training/recommendations?state=${encodeURIComponent(stateVal)}&sector=${encodeURIComponent(sectorVal)}`)
      .then((d) => setItems(d.recommendations || []))
      .catch(() => {});
  }, [stateVal, sectorVal]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Smart Training Recommendation Engine</h1>
          <p className="text-sm text-slate-400 mt-1">
            AI-prioritized NSQF courses aligned to regional skill deficits, future industry demand, and training seat capacity.
          </p>
        </div>
        <div className="flex gap-2">
          <select value={stateVal} onChange={(e) => setStateVal(e.target.value)} className="kv-input w-40 py-2">
            <option value="All">All States</option>
            {(filters.states || []).map((s: string) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={sectorVal} onChange={(e) => setSectorVal(e.target.value)} className="kv-input w-48 py-2">
            <option value="All">All Sectors</option>
            {(filters.industries || []).map((i: string) => <option key={i} value={i}>{i}</option>)}
          </select>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {items.map((c) => (
          <div key={c.id} className="kv-card p-5 flex flex-col justify-between space-y-4">
            <div>
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <GraduationCap className="h-5 w-5 text-cyan-400 shrink-0" />
                  <h3 className="font-display text-base font-bold text-white">{c.recommended_course}</h3>
                </div>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold uppercase shrink-0 ${
                    c.priority_level === 'Critical'
                      ? 'bg-rose-500/20 text-rose-300 border border-rose-500/30'
                      : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                  }`}
                >
                  {c.priority_level} Priority
                </span>
              </div>

              <div className="mt-1.5 flex flex-wrap items-center gap-3 text-xs text-slate-400">
                <span className="inline-flex items-center gap-1"><MapPin className="h-3.5 w-3.5 text-blue-400" /> {c.target_district}, {c.target_state}</span>
                <span>• {c.sector}</span>
                <span>• NSQF Level {c.nsqf_level}</span>
                <span>• {c.duration_weeks} Weeks</span>
              </div>

              <div className="mt-3 flex flex-wrap gap-1.5">
                {c.required_skills.map((s: string) => (
                  <span key={s} className="rounded-lg bg-[#071124] border border-slate-700/80 px-2.5 py-1 text-[11px] text-cyan-200">
                    {s}
                  </span>
                ))}
              </div>

              <p className="mt-3 rounded-xl bg-[#071124] border border-slate-800 p-3 text-xs text-slate-300 leading-relaxed">
                {c.explanation}
              </p>
            </div>

            <div className="grid grid-cols-3 gap-2 pt-3 border-t border-slate-800 text-xs">
              <div>
                <div className="text-[10px] text-slate-400">Batch Capacity</div>
                <div className="font-bold text-white">{c.training_capacity} ({c.utilization_pct}% full)</div>
              </div>
              <div>
                <div className="text-[10px] text-slate-400">District Gap</div>
                <div className="font-bold text-rose-400">{c.district_skill_gap.toLocaleString()}</div>
              </div>
              <div>
                <div className="text-[10px] text-slate-400">Est. Placement</div>
                <div className="font-bold text-emerald-400">{c.placement_rate_pct}%</div>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

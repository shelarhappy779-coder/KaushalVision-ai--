import React, { useEffect, useState } from 'react';
import { Building2, Layers, PlusCircle, TrendingUp } from 'lucide-react';
import { apiRequest } from '../lib/api';

export const CapacityOptimizerPage: React.FC = () => {
  const [data, setData] = useState<any>(null);
  const [stateVal, setStateVal] = useState('All');

  useEffect(() => {
    apiRequest(`/training/capacity-optimizer?state=${encodeURIComponent(stateVal)}`)
      .then(setData)
      .catch(() => {});
  }, [stateVal]);

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Training Capacity Optimizer</h1>
          <p className="text-sm text-slate-400 mt-1">
            Strategic planner for Government & Training Institutes: courses to introduce, batches to expand, and new centres needed.
          </p>
        </div>
        <select value={stateVal} onChange={(e) => setStateVal(e.target.value)} className="kv-input w-44 py-2">
          <option value="All">All India</option>
          <option value="Gujarat">Gujarat (Featured)</option>
          <option value="Maharashtra">Maharashtra</option>
          <option value="Karnataka">Karnataka</option>
          <option value="Tamil Nadu">Tamil Nadu</option>
          <option value="Rajasthan">Rajasthan</option>
        </select>
      </div>

      {data && (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">Districts Analyzed</div>
              <div className="font-display text-2xl font-bold text-white mt-1">{data.summary.total_districts_analyzed}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">New Centres Recommended</div>
              <div className="font-display text-2xl font-bold text-cyan-300 mt-1">{data.summary.total_new_centres_recommended}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">New Courses to Introduce</div>
              <div className="font-display text-2xl font-bold text-amber-300 mt-1">{data.summary.courses_to_introduce_count}</div>
            </div>
            <div className="kv-card p-4">
              <div className="text-xs text-slate-400">Existing Batches to Expand</div>
              <div className="font-display text-2xl font-bold text-emerald-300 mt-1">{data.summary.courses_to_expand_count}</div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Courses to Introduce */}
            <div className="kv-card p-5 space-y-3">
              <h2 className="font-display text-base font-bold text-white flex items-center gap-2">
                <PlusCircle className="h-4 w-4 text-cyan-400" /> Courses Recommended to Introduce
              </h2>
              <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
                {data.courses_to_introduce.map((c: any, idx: number) => (
                  <div key={idx} className="rounded-xl bg-[#071124] border border-slate-800 p-3 flex items-center justify-between gap-3">
                    <div>
                      <div className="text-sm font-semibold text-white">{c.proposed_course}</div>
                      <div className="text-xs text-slate-400">{c.district}, {c.state} • {c.sector}</div>
                    </div>
                    <div className="text-right shrink-0">
                      <div className="text-xs font-bold text-rose-300">{c.estimated_trainee_requirement.toLocaleString()} trainees</div>
                      <div className="text-[10px] text-amber-300">{c.priority}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Courses to Expand */}
            <div className="kv-card p-5 space-y-3">
              <h2 className="font-display text-base font-bold text-white flex items-center gap-2">
                <TrendingUp className="h-4 w-4 text-emerald-400" /> Existing Courses to Expand
              </h2>
              <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
                {data.courses_to_expand.map((c: any, idx: number) => (
                  <div key={idx} className="rounded-xl bg-[#071124] border border-slate-800 p-3 flex items-center justify-between gap-3">
                    <div>
                      <div className="text-sm font-semibold text-white">{c.course_title}</div>
                      <div className="text-xs text-slate-400">{c.district}, {c.state} • Utilization {c.utilization_pct}%</div>
                    </div>
                    <div className="text-right shrink-0">
                      <div className="text-xs font-bold text-cyan-300">{c.current_capacity} → {c.recommended_capacity} seats</div>
                      <div className="text-[10px] text-slate-400">{c.priority} Priority</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* District Infrastructure Plan */}
          <div className="kv-card p-5 overflow-x-auto">
            <h2 className="font-display text-base font-bold text-white mb-3 flex items-center gap-2">
              <Building2 className="h-4 w-4 text-blue-400" /> District Training Centre & Trainee Capacity Matrix
            </h2>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-3">District</th>
                  <th className="py-2 pr-3">Centres</th>
                  <th className="py-2 pr-3">Annual Capacity</th>
                  <th className="py-2 pr-3">Trainee Deficit</th>
                  <th className="py-2 pr-3">New Centres Needed</th>
                  <th className="py-2 pr-3">Priority Sectors</th>
                  <th className="py-2">Action Plan</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {data.district_capacity_plans.map((d: any) => (
                  <tr key={`${d.state}-${d.district}`}>
                    <td className="py-2.5 pr-3 font-semibold text-white">{d.district}, {d.state}</td>
                    <td className="py-2.5 pr-3 text-slate-300">{d.centres_count}</td>
                    <td className="py-2.5 pr-3 text-slate-300">{d.current_annual_capacity.toLocaleString()} ({d.utilization_pct}%)</td>
                    <td className="py-2.5 pr-3 font-bold text-rose-400">{d.estimated_trainee_requirement.toLocaleString()}</td>
                    <td className="py-2.5 pr-3 font-bold text-cyan-300">+{d.recommended_new_centres}</td>
                    <td className="py-2.5 pr-3 text-slate-300">{d.priority_sectors.slice(0, 2).join(', ')}</td>
                    <td className="py-2.5">
                      <span className="rounded-lg bg-blue-500/15 border border-blue-500/30 px-2 py-0.5 text-[10px] text-blue-200">
                        {d.action_status}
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

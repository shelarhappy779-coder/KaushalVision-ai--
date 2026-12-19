import React, { useEffect, useState } from 'react';
import { BrainCircuit, Database, ShieldAlert } from 'lucide-react';
import { apiRequest } from '../lib/api';

export const ExplainableAIPage: React.FC = () => {
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    apiRequest('/intelligence/explainable-ai').then(setData).catch(() => {});
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Explainable AI (XAI) & Model Transparency</h1>
        <p className="text-sm text-slate-400 mt-1">
          Inspect why demand is shifting, feature weight attribution, historical training windows, model limitations, and data provenance.
        </p>
      </div>

      {data && (
        <>
          {/* Responsible AI Safeguards */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="kv-card p-4 border-cyan-500/30">
              <div className="text-xs font-bold uppercase text-cyan-400 mb-1 flex items-center gap-1.5">
                <ShieldAlert className="h-4 w-4" /> Bias Monitoring
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">{data.responsible_ai_safeguards.bias_monitoring}</p>
            </div>
            <div className="kv-card p-4 border-blue-500/30">
              <div className="text-xs font-bold uppercase text-blue-300 mb-1 flex items-center gap-1.5">
                <BrainCircuit className="h-4 w-4" /> Human-in-the-Loop
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">{data.responsible_ai_safeguards.human_verification}</p>
            </div>
            <div className="kv-card p-4 border-emerald-500/30">
              <div className="text-xs font-bold uppercase text-emerald-300 mb-1 flex items-center gap-1.5">
                <Database className="h-4 w-4" /> Transparency Policy
              </div>
              <p className="text-xs text-slate-300 leading-relaxed">{data.responsible_ai_safeguards.transparency_policy}</p>
            </div>
          </div>

          {/* Prediction Cards */}
          <div className="space-y-4">
            {data.predictions.map((p: any) => (
              <div key={p.id} className="kv-card p-5 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="rounded bg-amber-500/20 border border-amber-400/30 px-2 py-0.5 text-[10px] font-bold text-amber-300 uppercase">
                        {p.provenance.replace(/_/g, ' ')}
                      </span>
                      <span className="text-xs text-cyan-300 font-semibold">{p.model_name} • {p.horizon_years}Y Horizon</span>
                    </div>
                    <h3 className="font-display text-lg font-bold text-white mt-1.5">
                      {p.skill_name} — {p.district}, {p.state} ({p.industry})
                    </h3>
                  </div>
                  <div className="text-right">
                    <div className="text-xl font-bold text-cyan-300">
                      {p.current_demand.toLocaleString()} → {p.predicted_demand.toLocaleString()}
                    </div>
                    <div className="text-xs text-slate-400">
                      MAE: {p.mae} • RMSE: {p.rmse} • Growth: {p.growth_pct >= 0 ? `+${p.growth_pct}%` : `${p.growth_pct}%`}
                    </div>
                  </div>
                </div>

                <p className="text-xs text-slate-200 bg-[#071124] border border-slate-800 rounded-xl p-3.5 leading-relaxed">
                  <strong>Why Demand Changes:</strong> {p.explanation?.why}
                </p>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <div className="text-xs font-semibold text-slate-400 mb-2">Feature / Factor Attribution</div>
                    <div className="space-y-1.5">
                      {(p.explanation?.influencing_factors || []).map((f: any) => (
                        <div key={f.factor} className="text-xs">
                          <div className="flex justify-between text-slate-300">
                            <span>{f.factor}</span>
                            <span className="text-cyan-300">{f.weight_pct}%</span>
                          </div>
                          <div className="h-1.5 bg-slate-800 rounded-full overflow-hidden">
                            <div className="h-full bg-gradient-to-r from-blue-500 to-cyan-400" style={{ width: `${Math.min(100, f.weight_pct)}%` }} />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div className="text-xs text-slate-400 space-y-1.5">
                    <div><strong className="text-slate-200">Historical Window:</strong> {p.explanation?.historical_window}</div>
                    <div><strong className="text-slate-200">Driving Skills:</strong> {(p.explanation?.driving_skills || []).join(', ')}</div>
                    <div><strong className="text-slate-200">Model Limitations:</strong> {(p.explanation?.limitations || []).join(' ')}</div>
                    <div><strong className="text-slate-200">Source & Date:</strong> {p.explanation?.data_source} ({p.explanation?.updated_at})</div>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </>
      )}
    </div>
  );
};

import React, { useState } from 'react';
import { Check, Plus, Save, Sparkles, X } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { NLPExtractResponse } from '../types';

const SAMPLE_JDS = [
  {
    label: 'Solar Technician (Prompt Example)',
    text: 'We require a solar technician with panel installation, electrical wiring, maintenance and electrical safety knowledge.',
  },
  {
    label: 'EV Battery & BMS Engineer (Ahmedabad)',
    text: 'Hiring EV Battery Diagnostics Engineer with 2-4 years experience in B.Tech or Diploma Electrical. Must know BMS testing, power electronics, high voltage electrical safety, and problem solving.',
  },
  {
    label: 'Semiconductor ATMP Cleanroom Operator',
    text: 'Looking for Diploma Electronics / B.Sc fresher for semiconductor cleanroom ops, wafer fabrication, SMT & PCB assembly, and ISO 9001 quality control in Gujarat.',
  },
];

export const NLPExtractorPage: React.FC = () => {
  const [text, setText] = useState(SAMPLE_JDS[0].text);
  const [result, setResult] = useState<NLPExtractResponse | null>(null);
  const [techSkills, setTechSkills] = useState<string[]>([]);
  const [softSkills, setSoftSkills] = useState<string[]>([]);
  const [newSkill, setNewSkill] = useState('');
  const [newType, setNewType] = useState<'tech' | 'soft'>('tech');
  const [loading, setLoading] = useState(false);
  const [savedMsg, setSavedMsg] = useState('');
  const [error, setError] = useState('');

  const handleExtract = async () => {
    setError('');
    setSavedMsg('');
    setLoading(true);
    try {
      const res = await apiRequest<NLPExtractResponse>('/intelligence/nlp/extract', {
        method: 'POST',
        body: JSON.stringify({ text }),
      });
      setResult(res);
      setTechSkills(res.technical_skills.map((s) => s.name));
      setSoftSkills(res.soft_skills.map((s) => s.name));
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleAddManual = () => {
    const clean = newSkill.trim();
    if (!clean) return;
    if (newType === 'tech' && !techSkills.includes(clean)) {
      setTechSkills([...techSkills, clean]);
    } else if (newType === 'soft' && !softSkills.includes(clean)) {
      setSoftSkills([...softSkills, clean]);
    }
    setNewSkill('');
  };

  const handleSaveCorrection = async () => {
    setError('');
    setSavedMsg('');
    try {
      const res = await apiRequest('/intelligence/nlp/correct', {
        method: 'POST',
        body: JSON.stringify({
          text,
          technical_skills: techSkills,
          soft_skills: softSkills,
          qualifications: result?.qualifications || [],
          job_roles: result?.job_roles || [],
          industry_sectors: result?.industry_sectors || [],
        }),
      });
      setSavedMsg(res.message);
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">NLP Automatic Skill Extraction</h1>
        <p className="text-sm text-slate-400 mt-1">
          Powered by spaCy PhraseMatcher + TF-IDF semantic similarity. Paste any job description to extract skills, roles, qualifications, and confidence scores with manual correction.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Input Panel */}
        <div className="lg:col-span-5 kv-card p-5 space-y-4">
          <div className="flex flex-wrap gap-2">
            {SAMPLE_JDS.map((s) => (
              <button
                key={s.label}
                type="button"
                onClick={() => setText(s.text)}
                className="rounded-lg border border-slate-700 bg-[#071124] px-2.5 py-1 text-[11px] text-cyan-300 hover:border-cyan-400 transition"
              >
                {s.label}
              </button>
            ))}
          </div>

          <textarea
            rows={7}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Paste any unstructured job description here..."
            className="kv-input"
          />

          <button onClick={handleExtract} disabled={loading || text.trim().length < 8} className="kv-btn-primary w-full">
            <Sparkles className="h-4 w-4" />
            {loading ? 'Analyzing with spaCy + TF-IDF...' : 'Extract Skills & Entities'}
          </button>

          {error && <div className="text-xs text-rose-400">{error}</div>}
          {result && (
            <div className="rounded-xl bg-[#071124] border border-slate-800 p-3 text-[11px] text-slate-400">
              Engine: <span className="text-cyan-300">{result.engine_metadata.spacy_pipeline}</span> • TF-IDF Semantic Matching Active
            </div>
          )}
        </div>

        {/* Output & Manual Correction Panel */}
        <div className="lg:col-span-7 kv-card p-5 space-y-5">
          {!result ? (
            <div className="h-64 flex flex-col items-center justify-center text-center text-slate-400 text-sm">
              <Sparkles className="h-8 w-8 text-cyan-400 mb-2 opacity-70" />
              Click <strong>"Extract Skills & Entities"</strong> to inspect categorized skills and confidence scores.
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div className="rounded-xl bg-[#071124] border border-slate-800 p-3.5">
                  <div className="text-xs font-semibold text-slate-400 mb-1">Job Roles & Sectors</div>
                  <div className="text-sm font-bold text-white">{result.job_roles.join(', ')}</div>
                  <div className="text-xs text-cyan-300 mt-1">{result.industry_sectors.join(' • ')}</div>
                </div>
                <div className="rounded-xl bg-[#071124] border border-slate-800 p-3.5">
                  <div className="text-xs font-semibold text-slate-400 mb-1">Qualifications & Experience</div>
                  <div className="text-sm font-semibold text-white">{result.qualifications.join(', ')}</div>
                  <div className="text-xs text-emerald-300 mt-1">Experience: {result.experience}</div>
                </div>
              </div>

              {/* Technical Skills with confidence */}
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-cyan-400 mb-2">
                  Extracted Technical Skills (Click × to remove)
                </div>
                <div className="flex flex-wrap gap-2">
                  {techSkills.map((skName) => {
                    const meta = result.technical_skills.find((x) => x.name === skName);
                    return (
                      <span
                        key={skName}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-blue-600/20 border border-cyan-500/40 px-3 py-1.5 text-xs font-semibold text-white"
                      >
                        {skName}
                        {meta && (
                          <span className="text-[10px] text-cyan-300 font-mono">
                            {Math.round(meta.confidence * 100)}%
                          </span>
                        )}
                        <button
                          onClick={() => setTechSkills(techSkills.filter((s) => s !== skName))}
                          className="text-slate-400 hover:text-rose-400"
                        >
                          <X className="h-3.5 w-3.5" />
                        </button>
                      </span>
                    );
                  })}
                </div>
              </div>

              {/* Soft Skills */}
              <div>
                <div className="text-xs font-bold uppercase tracking-wider text-indigo-300 mb-2">Soft & Safety Skills</div>
                <div className="flex flex-wrap gap-2">
                  {softSkills.length === 0 ? (
                    <span className="text-xs text-slate-500">No soft skills explicitly matched.</span>
                  ) : (
                    softSkills.map((skName) => (
                      <span
                        key={skName}
                        className="inline-flex items-center gap-1.5 rounded-xl bg-indigo-500/15 border border-indigo-400/35 px-3 py-1.5 text-xs text-indigo-200"
                      >
                        {skName}
                        <button onClick={() => setSoftSkills(softSkills.filter((s) => s !== skName))} className="hover:text-rose-400">
                          <X className="h-3.5 w-3.5" />
                        </button>
                      </span>
                    ))
                  )}
                </div>
              </div>

              {/* Related Skills */}
              {result.related_skills.length > 0 && (
                <div>
                  <div className="text-xs font-semibold text-slate-400 mb-1.5">Suggested Related Skills (Click + to add)</div>
                  <div className="flex flex-wrap gap-1.5">
                    {result.related_skills.map((rel) => (
                      <button
                        key={rel}
                        type="button"
                        onClick={() => !techSkills.includes(rel) && setTechSkills([...techSkills, rel])}
                        className="rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1 text-xs text-slate-300 hover:border-cyan-400 hover:text-cyan-300"
                      >
                        + {rel}
                      </button>
                    ))}
                  </div>
                </div>
              )}

              {/* Manual Correction Bar */}
              <div className="pt-3 border-t border-slate-800 flex flex-wrap gap-2 items-center">
                <input
                  value={newSkill}
                  onChange={(e) => setNewSkill(e.target.value)}
                  placeholder="Manually add missing skill..."
                  className="kv-input flex-1 min-w-[180px]"
                />
                <select value={newType} onChange={(e) => setNewType(e.target.value as 'tech' | 'soft')} className="kv-input w-32">
                  <option value="tech">Technical</option>
                  <option value="soft">Soft</option>
                </select>
                <button type="button" onClick={handleAddManual} className="kv-btn-secondary">
                  <Plus className="h-4 w-4" /> Add
                </button>
                <button type="button" onClick={handleSaveCorrection} className="kv-btn-primary">
                  <Save className="h-4 w-4" /> Save Verified
                </button>
              </div>

              {savedMsg && (
                <div className="flex items-center gap-2 text-xs text-emerald-300 bg-emerald-500/10 border border-emerald-500/30 rounded-xl p-2.5">
                  <Check className="h-4 w-4" /> {savedMsg}
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
};

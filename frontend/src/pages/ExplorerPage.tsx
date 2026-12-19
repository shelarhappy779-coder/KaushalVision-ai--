import React, { useEffect, useState } from 'react';
import { Briefcase, MapPin, Search, Sparkles } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { JobPosting } from '../types';

export const ExplorerPage: React.FC = () => {
  const [jobs, setJobs] = useState<JobPosting[]>([]);
  const [filters, setFilters] = useState<any>({ states: [], industries: [] });
  const [search, setSearch] = useState('');
  const [stateFilter, setStateFilter] = useState('All');
  const [industryFilter, setIndustryFilter] = useState('All');
  const [sourceFilter, setSourceFilter] = useState('All');
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    apiRequest('/jobs/filters').then(setFilters).catch(() => {});
  }, []);

  const loadJobs = () => {
    setLoading(true);
    const params = new URLSearchParams();
    if (search.trim()) params.set('search', search.trim());
    if (stateFilter !== 'All') params.set('state', stateFilter);
    if (industryFilter !== 'All') params.set('industry', industryFilter);
    if (sourceFilter !== 'All') params.set('source_type', sourceFilter);

    apiRequest<JobPosting[]>(`/jobs?${params.toString()}`)
      .then(setJobs)
      .catch(() => setJobs([]))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadJobs();
  }, [stateFilter, industryFilter, sourceFilter]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Labour Market Explorer</h1>
        <p className="text-sm text-slate-400 mt-1">
          Explore regional job demand, salary ranges, required qualifications, and NLP-tagged skills across India.
        </p>
      </div>

      {/* Filter Bar */}
      <div className="kv-card p-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
        <div className="lg:col-span-2 relative">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
          <input
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadJobs()}
            placeholder="Search job title, company, or skill..."
            className="kv-input pl-9"
          />
        </div>
        <select value={stateFilter} onChange={(e) => setStateFilter(e.target.value)} className="kv-input">
          <option value="All">All States</option>
          {(filters.states || []).map((st: string) => (
            <option key={st} value={st}>{st}</option>
          ))}
        </select>
        <select value={industryFilter} onChange={(e) => setIndustryFilter(e.target.value)} className="kv-input">
          <option value="All">All Industries</option>
          {(filters.industries || []).map((ind: string) => (
            <option key={ind} value={ind}>{ind}</option>
          ))}
        </select>
        <div className="flex gap-2">
          <select value={sourceFilter} onChange={(e) => setSourceFilter(e.target.value)} className="kv-input">
            <option value="All">All Sources</option>
            <option value="sample">Sample</option>
            <option value="imported">Imported</option>
            <option value="verified">Verified</option>
          </select>
          <button onClick={loadJobs} className="kv-btn-primary shrink-0">Go</button>
        </div>
      </div>

      {loading ? (
        <div className="text-sm text-slate-400 py-10 text-center">Loading labour market postings...</div>
      ) : jobs.length === 0 ? (
        <div className="kv-card p-10 text-center text-slate-400">
          No job postings match your current filters. Try clearing filters or uploading new records in Data Management.
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {jobs.map((job) => (
            <div key={job.id} className="kv-card p-5 hover:border-cyan-500/40 transition flex flex-col justify-between">
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="font-display text-base font-bold text-white">{job.title}</h3>
                    <div className="text-xs text-slate-400 mt-0.5">{job.company} • {job.industry}</div>
                  </div>
                  <span className="rounded-full border border-cyan-500/30 bg-cyan-500/10 px-2.5 py-0.5 text-[11px] font-semibold text-cyan-300 uppercase">
                    {job.source_type}
                  </span>
                </div>

                <p className="mt-3 text-xs text-slate-300 leading-relaxed line-clamp-3">{job.description}</p>

                <div className="mt-3 flex flex-wrap gap-1.5">
                  {job.skills.map((sk) => (
                    <span
                      key={sk.name}
                      className="inline-flex items-center gap-1 rounded-lg bg-[#071124] border border-slate-700/80 px-2 py-1 text-[11px] text-cyan-200"
                    >
                      <Sparkles className="h-3 w-3 text-cyan-400" />
                      {sk.name}
                    </span>
                  ))}
                </div>
              </div>

              <div className="mt-4 pt-3 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
                <span className="inline-flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5 text-blue-400" /> {job.district}, {job.state}
                </span>
                <span>₹{job.min_salary.toLocaleString()} – ₹{job.max_salary.toLocaleString()}/mo</span>
                <span className="inline-flex items-center gap-1 text-emerald-300 font-semibold">
                  <Briefcase className="h-3.5 w-3.5" /> {job.openings_count} openings
                </span>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};

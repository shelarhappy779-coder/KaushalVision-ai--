import React, { useEffect, useState } from 'react';
import { CheckCircle2, Edit3, FileSpreadsheet, Plus, Trash2, Upload } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { JobPosting } from '../types';
import { useAuth } from '../context/AuthContext';

export const DataManagementPage: React.FC = () => {
  const { user, hasPermission } = useAuth();
  const canEdit = hasPermission('manage_data');

  const [tab, setTab] = useState<'records' | 'upload' | 'historical'>('records');
  const [jobs, setJobs] = useState<JobPosting[]>([]);
  const [historical, setHistorical] = useState<any[]>([]);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [uploadReport, setUploadReport] = useState<any>(null);
  const [message, setMessage] = useState('');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    title: '',
    company: '',
    industry: 'Renewable Energy',
    state: 'Gujarat',
    district: 'Ahmedabad',
    min_salary: 22000,
    max_salary: 38000,
    experience_min: 1,
    experience_max: 3,
    qualification: 'ITI / Diploma',
    openings_count: 10,
    description: '',
  });

  const loadJobs = () => {
    apiRequest<JobPosting[]>('/jobs?limit=150').then(setJobs).catch(() => {});
  };

  useEffect(() => {
    loadJobs();
    apiRequest('/jobs/historical-series?state=All').then(setHistorical).catch(() => {});
  }, []);

  const handleSaveJob = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setMessage('');
    setSubmitting(true);
    try {
      if (editingId) {
        await apiRequest(`/jobs/${editingId}`, {
          method: 'PUT',
          body: JSON.stringify(form),
        });
        setMessage(`Updated job record #${editingId}.`);
        setEditingId(null);
      } else {
        const res = await apiRequest('/jobs', {
          method: 'POST',
          body: JSON.stringify(form),
        });
        setMessage(res.message);
      }
      setForm({
        title: '',
        company: '',
        industry: 'Renewable Energy',
        state: 'Gujarat',
        district: 'Ahmedabad',
        min_salary: 22000,
        max_salary: 38000,
        experience_min: 1,
        experience_max: 3,
        qualification: 'ITI / Diploma',
        openings_count: 10,
        description: '',
      });
      loadJobs();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDelete = async (id: number) => {
    setError('');
    setMessage('');
    try {
      await apiRequest(`/jobs/${id}`, { method: 'DELETE' });
      setMessage(`Deleted record #${id}.`);
      loadJobs();
    } catch (err: any) {
      setError(err.message);
    }
  };

  const handleEditClick = (job: JobPosting) => {
    setEditingId(job.id);
    setForm({
      title: job.title,
      company: job.company,
      industry: job.industry,
      state: job.state,
      district: job.district,
      min_salary: job.min_salary,
      max_salary: job.max_salary,
      experience_min: job.experience_min,
      experience_max: job.experience_max,
      qualification: job.qualification,
      openings_count: job.openings_count,
      description: job.description,
    });
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError('');
    setUploadReport(null);
    setSubmitting(true);
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await apiRequest('/jobs/upload', { method: 'POST', body: fd });
      setUploadReport(res);
      loadJobs();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  const downloadSampleCSV = () => {
    const csv =
      'job_title,company,industry,state,district,min_salary,max_salary,experience,qualification,description,openings\n' +
      'Solar O&M Field Engineer,GigaSun Gujarat,Renewable Energy,Gujarat,Ahmedabad,28000,45000,2,Diploma Electrical,"Solar panel installation, electrical wiring, preventive maintenance and electrical safety.",15\n' +
      'EV Diagnostics Specialist,AutoVolt India,Electric Vehicles,Gujarat,Surat,32000,52000,2,B.Tech / Diploma,"EV battery diagnostics, BMS calibration, power electronics testing.",10\n';
    const blob = new Blob([csv], { type: 'text/csv' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 'kaushalvision_sample_upload.csv';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Labour Market Data Management</h1>
          <p className="text-sm text-slate-400 mt-1">
            Ingest CSV/Excel datasets, enter jobs manually, run duplicate & validation checks, and manage historical series.
          </p>
        </div>
        <div className="flex gap-2">
          {(['records', 'upload', 'historical'] as const).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded-xl px-3.5 py-2 text-xs font-semibold capitalize transition ${
                tab === t ? 'bg-blue-600 text-white' : 'bg-slate-800/80 text-slate-300 hover:bg-slate-700'
              }`}
            >
              {t === 'records' ? 'Manual & Records' : t === 'upload' ? 'CSV / Excel Upload' : 'Historical Data'}
            </button>
          ))}
        </div>
      </div>

      {!canEdit && (
        <div className="rounded-xl border border-amber-500/40 bg-amber-500/10 p-3.5 text-xs text-amber-200">
          Signed in as <strong>{user?.role_display_name || 'Guest'}</strong>. Write operations require Super Admin, Government Analyst, or Industry / Employer role.
        </div>
      )}

      {message && (
        <div className="rounded-xl border border-emerald-500/40 bg-emerald-500/10 p-3.5 text-xs text-emerald-200 flex items-center gap-2">
          <CheckCircle2 className="h-4 w-4" /> {message}
        </div>
      )}
      {error && (
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-3.5 text-xs text-rose-200">{error}</div>
      )}

      {tab === 'upload' && (
        <div className="kv-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="font-display text-lg font-bold text-white">Bulk CSV / Excel Ingestion</h2>
              <p className="text-xs text-slate-400">
                Automatic header normalization, missing value cleaning, SHA-256 duplicate detection, and NLP skill tagging.
              </p>
            </div>
            <button onClick={downloadSampleCSV} className="kv-btn-secondary text-xs">
              <FileSpreadsheet className="h-4 w-4 text-cyan-400" /> Download Sample CSV Template
            </button>
          </div>

          <label className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-cyan-500/35 bg-[#071124] p-10 cursor-pointer hover:border-cyan-400 transition">
            <Upload className="h-9 w-9 text-cyan-400 mb-3" />
            <span className="text-sm font-semibold text-white">
              {submitting ? 'Processing, cleaning & deduplicating...' : 'Click to upload .CSV or .XLSX dataset'}
            </span>
            <span className="text-xs text-slate-400 mt-1">
              Required columns: job_title, industry, description
            </span>
            <input
              type="file"
              accept=".csv,.xlsx,.xls"
              disabled={!canEdit || submitting}
              onChange={handleFileUpload}
              className="hidden"
            />
          </label>

          {uploadReport && (
            <div className="rounded-2xl border border-emerald-500/30 bg-[#071428] p-5 grid grid-cols-2 sm:grid-cols-5 gap-4">
              <div><div className="text-xs text-slate-400">Rows Parsed</div><div className="text-xl font-bold text-white">{uploadReport.total_rows}</div></div>
              <div><div className="text-xs text-slate-400">Inserted</div><div className="text-xl font-bold text-emerald-400">{uploadReport.inserted}</div></div>
              <div><div className="text-xs text-slate-400">Duplicates Skipped</div><div className="text-xl font-bold text-amber-400">{uploadReport.duplicates_skipped}</div></div>
              <div><div className="text-xs text-slate-400">Fields Cleaned</div><div className="text-xl font-bold text-cyan-400">{uploadReport.cleaned_fields_normalized}</div></div>
              <div><div className="text-xs text-slate-400">Invalid Rows</div><div className="text-xl font-bold text-rose-400">{uploadReport.invalid_count}</div></div>
            </div>
          )}
        </div>
      )}

      {tab === 'records' && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Manual Entry / Edit Form */}
          <form onSubmit={handleSaveJob} className="lg:col-span-5 kv-card p-5 space-y-3 h-fit">
            <h2 className="font-display text-base font-bold text-white flex items-center gap-2">
              <Plus className="h-4 w-4 text-cyan-400" />
              {editingId ? `Edit Job Record #${editingId}` : 'Manual Job Demand Entry'}
            </h2>
            <input required value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} placeholder="Job Title (e.g. Solar PV Technician)" className="kv-input" />
            <div className="grid grid-cols-2 gap-2.5">
              <input required value={form.company} onChange={(e) => setForm({ ...form, company: e.target.value })} placeholder="Employer / Company" className="kv-input" />
              <input required value={form.industry} onChange={(e) => setForm({ ...form, industry: e.target.value })} placeholder="Industry Sector" className="kv-input" />
            </div>
            <div className="grid grid-cols-2 gap-2.5">
              <input required value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} placeholder="State" className="kv-input" />
              <input required value={form.district} onChange={(e) => setForm({ ...form, district: e.target.value })} placeholder="District" className="kv-input" />
            </div>
            <div className="grid grid-cols-3 gap-2.5">
              <input type="number" min={0} value={form.min_salary} onChange={(e) => setForm({ ...form, min_salary: Number(e.target.value) })} placeholder="Min Salary" className="kv-input" />
              <input type="number" min={0} value={form.max_salary} onChange={(e) => setForm({ ...form, max_salary: Number(e.target.value) })} placeholder="Max Salary" className="kv-input" />
              <input type="number" min={1} value={form.openings_count} onChange={(e) => setForm({ ...form, openings_count: Number(e.target.value) })} placeholder="Openings" className="kv-input" />
            </div>
            <div className="grid grid-cols-3 gap-2.5">
              <input type="number" step="0.5" min={0} value={form.experience_min} onChange={(e) => setForm({ ...form, experience_min: Number(e.target.value) })} placeholder="Min Exp" className="kv-input" />
              <input type="number" step="0.5" min={0} value={form.experience_max} onChange={(e) => setForm({ ...form, experience_max: Number(e.target.value) })} placeholder="Max Exp" className="kv-input" />
              <input value={form.qualification} onChange={(e) => setForm({ ...form, qualification: e.target.value })} placeholder="Qualification" className="kv-input" />
            </div>
            <textarea
              required
              minLength={10}
              rows={3}
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
              placeholder="Job Description (skills are automatically extracted via NLP on save)..."
              className="kv-input"
            />
            <div className="flex gap-2">
              <button type="submit" disabled={!canEdit || submitting} className="kv-btn-primary flex-1">
                {editingId ? 'Save Changes' : 'Validate & Add Record'}
              </button>
              {editingId && (
                <button type="button" onClick={() => setEditingId(null)} className="kv-btn-secondary">Cancel</button>
              )}
            </div>
          </form>

          {/* Records Table */}
          <div className="lg:col-span-7 kv-card p-5 overflow-x-auto">
            <h2 className="font-display text-base font-bold text-white mb-3">
              Database Job Records ({jobs.length})
            </h2>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="py-2 pr-3">Title & Company</th>
                  <th className="py-2 pr-3">Location</th>
                  <th className="py-2 pr-3">Salary</th>
                  <th className="py-2 pr-3">Openings</th>
                  <th className="py-2 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {jobs.map((j) => (
                  <tr key={j.id} className="hover:bg-slate-900/50">
                    <td className="py-2.5 pr-3">
                      <div className="font-semibold text-white">{j.title}</div>
                      <div className="text-[11px] text-slate-400">{j.company} • {j.industry}</div>
                    </td>
                    <td className="py-2.5 pr-3 text-slate-300">{j.district}, {j.state}</td>
                    <td className="py-2.5 pr-3 text-slate-300">₹{j.min_salary.toLocaleString()}–{j.max_salary.toLocaleString()}</td>
                    <td className="py-2.5 pr-3 font-semibold text-cyan-300">{j.openings_count}</td>
                    <td className="py-2.5 text-right whitespace-nowrap">
                      {canEdit && (
                        <>
                          <button onClick={() => handleEditClick(j)} className="p-1.5 text-slate-400 hover:text-cyan-400" title="Edit">
                            <Edit3 className="h-3.5 w-3.5" />
                          </button>
                          <button onClick={() => handleDelete(j.id)} className="p-1.5 text-slate-400 hover:text-rose-400" title="Delete">
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'historical' && (
        <div className="kv-card p-5 overflow-x-auto">
          <h2 className="font-display text-base font-bold text-white mb-3">
            Historical Demand & Supply Time-Series ({historical.length} sampled rows)
          </h2>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2 pr-3">Period</th>
                <th className="py-2 pr-3">State / District</th>
                <th className="py-2 pr-3">Industry</th>
                <th className="py-2 pr-3">Skill</th>
                <th className="py-2 pr-3">Demand</th>
                <th className="py-2 pr-3">Supply</th>
                <th className="py-2 pr-3">Provenance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {historical.slice(0, 60).map((h) => (
                <tr key={h.id}>
                  <td className="py-2 pr-3 font-mono text-cyan-300">{h.period_date}</td>
                  <td className="py-2 pr-3 text-slate-200">{h.district}, {h.state}</td>
                  <td className="py-2 pr-3 text-slate-300">{h.industry}</td>
                  <td className="py-2 pr-3 text-white font-medium">{h.skill_name}</td>
                  <td className="py-2 pr-3 text-cyan-300 font-semibold">{h.demand_count.toLocaleString()}</td>
                  <td className="py-2 pr-3 text-blue-300">{h.supply_count.toLocaleString()}</td>
                  <td className="py-2 pr-3 uppercase text-[10px] text-amber-300">{h.provenance}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

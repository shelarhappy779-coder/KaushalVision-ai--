import React, { useEffect, useState } from 'react';
import { FileDown, FileSpreadsheet, FileText } from 'lucide-react';
import { apiRequest, downloadBlob } from '../lib/api';

const REPORT_CARDS = [
  {
    id: 'labour_market',
    title: 'Labour Market Intelligence Report',
    desc: 'Comprehensive summary of regional job postings, salary benchmarks, openings, and source provenance.',
  },
  {
    id: 'skill_gap',
    title: 'Skill Gap Analysis Report',
    desc: 'Demand vs. Workforce Supply breakdown using Skill Gap = Predicted Demand − Available Supply.',
  },
  {
    id: 'district',
    title: 'District Intelligence Report',
    desc: 'District-level shortages, industrial clusters, and workforce metrics featuring Gujarat hubs.',
  },
  {
    id: 'forecast',
    title: 'Future Demand Forecast Report',
    desc: 'Comparative 3-year ML forecast metrics (Linear Regression, Random Forest, XGBoost, ARIMA) with MAE/RMSE.',
  },
  {
    id: 'training',
    title: 'Training Recommendation Report',
    desc: 'Priority NSQF courses, training capacities, seat utilization, and placement outcomes.',
  },
];

export const ReportsPage: React.FC = () => {
  const [stateVal, setStateVal] = useState('All');
  const [states, setStates] = useState<string[]>([]);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    apiRequest('/jobs/filters')
      .then((d) => setStates(d.states || []))
      .catch(() => {});
  }, []);

  const handleDownload = async (reportId: string, fmt: 'pdf' | 'csv') => {
    setBusy(`${reportId}-${fmt}`);
    setError('');
    try {
      await downloadBlob(
        `/tools/reports/download?report_type=${encodeURIComponent(reportId)}&fmt=${fmt}&state=${encodeURIComponent(stateVal)}`,
        `kaushalvision_${reportId}_${stateVal.toLowerCase()}.${fmt}`
      );
    } catch (err: any) {
      setError(err.message);
    } finally {
      setBusy('');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white">Intelligence Report Generator</h1>
          <p className="text-sm text-slate-400 mt-1">
            Export publication-ready PDF reports (with embedded analytics charts, methodology & provenance) and CSV datasets.
          </p>
        </div>
        <select value={stateVal} onChange={(e) => setStateVal(e.target.value)} className="kv-input w-48 py-2">
          <option value="All">All India Scope</option>
          {states.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </div>

      {error && <div className="rounded-xl bg-rose-500/10 border border-rose-500/30 p-3 text-xs text-rose-200">{error}</div>}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {REPORT_CARDS.map((rc) => (
          <div key={rc.id} className="kv-card p-5 flex flex-col justify-between space-y-4">
            <div>
              <div className="flex items-center gap-2 text-cyan-400 text-xs font-semibold uppercase tracking-wider mb-1">
                <FileText className="h-4 w-4" /> Official Export Format
              </div>
              <h3 className="font-display text-lg font-bold text-white">{rc.title}</h3>
              <p className="text-xs text-slate-400 mt-1 leading-relaxed">{rc.desc}</p>
            </div>
            <div className="flex gap-3 pt-2 border-t border-slate-800">
              <button
                onClick={() => handleDownload(rc.id, 'pdf')}
                disabled={busy === `${rc.id}-pdf`}
                className="kv-btn-primary flex-1 text-xs"
              >
                <FileDown className="h-4 w-4" />
                {busy === `${rc.id}-pdf` ? 'Generating PDF...' : 'Download PDF (with Charts)'}
              </button>
              <button
                onClick={() => handleDownload(rc.id, 'csv')}
                disabled={busy === `${rc.id}-csv`}
                className="kv-btn-secondary flex-1 text-xs"
              >
                <FileSpreadsheet className="h-4 w-4 text-emerald-400" />
                {busy === `${rc.id}-csv` ? 'Exporting...' : 'Download CSV'}
              </button>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

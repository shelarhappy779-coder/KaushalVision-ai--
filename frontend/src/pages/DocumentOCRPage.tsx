import React, { useEffect, useState } from 'react';
import { CheckCircle2, FileCheck2, ShieldAlert, Upload } from 'lucide-react';
import { apiRequest } from '../lib/api';
import { useAuth } from '../context/AuthContext';

export const DocumentOCRPage: React.FC = () => {
  const { user } = useAuth();
  const [previewUrl, setPreviewUrl] = useState<string>('');
  const [result, setResult] = useState<any>(null);
  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [verifyMsg, setVerifyMsg] = useState('');

  const [editFields, setEditFields] = useState({
    candidate_name: '',
    certificate_title: '',
    institution: '',
    course_details: '',
    reviewer_notes: '',
  });

  const loadHistory = () => {
    apiRequest('/tools/ocr/history').then(setHistory).catch(() => {});
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setPreviewUrl(URL.createObjectURL(file));
    setLoading(true);
    setError('');
    setVerifyMsg('');
    try {
      const fd = new FormData();
      fd.append('file', file);
      const res = await apiRequest('/tools/ocr/upload', { method: 'POST', body: fd });
      setResult(res);
      setEditFields({
        candidate_name: res.candidate_name || '',
        certificate_title: res.certificate_title || '',
        institution: res.institution || '',
        course_details: res.course_details || '',
        reviewer_notes: '',
      });
      loadHistory();
    } catch (err: any) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleVerify = async (status: 'verified' | 'flagged') => {
    if (!result?.id) return;
    setError('');
    try {
      await apiRequest(`/tools/ocr/${result.id}/verify`, {
        method: 'PUT',
        body: JSON.stringify({
          ...editFields,
          extracted_skills: result.extracted_skills || [],
          verification_status: status,
        }),
      });
      setVerifyMsg(`Document #${result.id} marked as ${status.toUpperCase()} by human reviewer.`);
      loadHistory();
    } catch (err: any) {
      setError(err.message);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="font-display text-2xl font-bold text-white">Computer Vision & Certificate OCR</h1>
        <p className="text-sm text-slate-400 mt-1">
          OpenCV image enhancement + RapidOCR / Tesseract extraction for training certificates, mark sheets, and qualification proofs.
        </p>
      </div>

      <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-3.5 text-xs text-amber-200 flex items-start gap-2.5">
        <ShieldAlert className="h-4 w-4 text-amber-400 shrink-0 mt-0.5" />
        <span>
          <strong>Responsible AI Safeguard:</strong> OCR assists administrative data entry only. KaushalVision AI <strong>never</strong> automatically certifies practical trade skills from document images — human verification is mandatory.
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Upload & Image Preview */}
        <div className="lg:col-span-5 kv-card p-5 space-y-4">
          <label className="flex flex-col items-center justify-center rounded-2xl border-2 border-dashed border-cyan-500/35 bg-[#071124] p-8 cursor-pointer hover:border-cyan-400 transition text-center">
            <Upload className="h-8 w-8 text-cyan-400 mb-2" />
            <span className="text-sm font-semibold text-white">
              {loading ? 'Running OpenCV + OCR Pipeline...' : 'Upload Certificate / Skill Document'}
            </span>
            <span className="text-xs text-slate-400 mt-1">Supports PNG, JPG, WEBP, BMP, TIFF (Max 8 MB)</span>
            <input type="file" accept=".png,.jpg,.jpeg,.webp,.bmp,.tiff" onChange={handleUpload} className="hidden" />
          </label>

          {previewUrl && (
            <div className="rounded-xl border border-slate-800 bg-[#071124] p-2">
              <img src={previewUrl} alt="Uploaded Certificate Preview" className="max-h-64 w-full object-contain rounded-lg" />
            </div>
          )}

          {error && <div className="text-xs text-rose-400">{error}</div>}
        </div>

        {/* Extracted Fields + Human Verification */}
        <div className="lg:col-span-7 kv-card p-5 space-y-4">
          {!result ? (
            <div className="h-64 flex flex-col items-center justify-center text-slate-400 text-sm text-center">
              <FileCheck2 className="h-8 w-8 text-cyan-400 mb-2 opacity-70" />
              Upload a certificate image to inspect extracted candidate fields, skills, and complete human review.
            </div>
          ) : (
            <>
              <div className="flex items-center justify-between text-xs">
                <span className="text-cyan-300 font-semibold">Engine: {result.engine_used}</span>
                <span className="rounded-full bg-blue-500/15 px-2.5 py-0.5 text-blue-200">
                  OCR Confidence: {Math.round((result.confidence || 0) * 100)}%
                </span>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Candidate Name</label>
                  <input value={editFields.candidate_name} onChange={(e) => setEditFields({ ...editFields, candidate_name: e.target.value })} className="kv-input" />
                </div>
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Certificate Title</label>
                  <input value={editFields.certificate_title} onChange={(e) => setEditFields({ ...editFields, certificate_title: e.target.value })} className="kv-input" />
                </div>
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Institution</label>
                  <input value={editFields.institution} onChange={(e) => setEditFields({ ...editFields, institution: e.target.value })} className="kv-input" />
                </div>
                <div>
                  <label className="block text-[11px] text-slate-400 mb-1">Course Details</label>
                  <input value={editFields.course_details} onChange={(e) => setEditFields({ ...editFields, course_details: e.target.value })} className="kv-input" />
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold text-slate-400 mb-1.5">Extracted Relevant Skills</div>
                <div className="flex flex-wrap gap-1.5">
                  {(result.extracted_skills || []).length === 0 ? (
                    <span className="text-xs text-slate-500">No ontology skills auto-detected; add in reviewer notes.</span>
                  ) : (
                    result.extracted_skills.map((sk: string) => (
                      <span key={sk} className="rounded-lg bg-cyan-500/15 border border-cyan-500/30 px-2.5 py-1 text-xs text-cyan-200">
                        {sk}
                      </span>
                    ))
                  )}
                </div>
              </div>

              <div>
                <div className="text-[11px] text-slate-400 mb-1">Raw OCR Transcript</div>
                <pre className="max-h-28 overflow-y-auto rounded-xl bg-[#071124] border border-slate-800 p-3 text-[11px] text-slate-300 whitespace-pre-wrap">
                  {result.raw_text}
                </pre>
              </div>

              <div className="flex flex-wrap gap-2 pt-2 border-t border-slate-800">
                <input
                  value={editFields.reviewer_notes}
                  onChange={(e) => setEditFields({ ...editFields, reviewer_notes: e.target.value })}
                  placeholder="Reviewer verification notes..."
                  className="kv-input flex-1 min-w-[200px]"
                />
                <button
                  type="button"
                  disabled={!user}
                  onClick={() => handleVerify('verified')}
                  className="kv-btn-primary"
                >
                  <CheckCircle2 className="h-4 w-4" /> Verify Document
                </button>
                <button
                  type="button"
                  disabled={!user}
                  onClick={() => handleVerify('flagged')}
                  className="kv-btn-secondary text-rose-300"
                >
                  Flag
                </button>
              </div>
              {!user && <div className="text-[11px] text-amber-300">Log in to submit human verification sign-off.</div>}
              {verifyMsg && <div className="text-xs text-emerald-300">{verifyMsg}</div>}
            </>
          )}
        </div>
      </div>

      {/* History */}
      {history.length > 0 && (
        <div className="kv-card p-5 overflow-x-auto">
          <h2 className="font-display text-base font-bold text-white mb-3">Recent OCR Verification Queue</h2>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 text-slate-400">
              <tr>
                <th className="py-2 pr-3">File</th>
                <th className="py-2 pr-3">Candidate</th>
                <th className="py-2 pr-3">Certificate & Institution</th>
                <th className="py-2 pr-3">Engine</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {history.map((h) => (
                <tr key={h.id}>
                  <td className="py-2 pr-3 text-slate-300">{h.filename}</td>
                  <td className="py-2 pr-3 font-semibold text-white">{h.candidate_name}</td>
                  <td className="py-2 pr-3 text-slate-300">{h.certificate_title} — {h.institution}</td>
                  <td className="py-2 pr-3 text-cyan-300">{h.ocr_engine}</td>
                  <td className="py-2">
                    <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold uppercase ${
                      h.verification_status === 'verified' ? 'bg-emerald-500/20 text-emerald-300'
                      : h.verification_status === 'flagged' ? 'bg-rose-500/20 text-rose-300'
                      : 'bg-amber-500/20 text-amber-300'
                    }`}>
                      {h.verification_status.replace(/_/g, ' ')}
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, KeyRound, ShieldCheck, UserPlus } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { KaushalLogo } from '../components/Logo';

const DEMO_ACCOUNTS = [
  { role: 'Super Admin', email: 'admin@kaushalvision.in', desc: 'Full governance, RBAC, data sources & audit logs' },
  { role: 'Government / Policy Analyst', email: 'policy@kaushalvision.in', desc: 'State/district intelligence & capacity planning' },
  { role: 'Industry / Employer', email: 'employer@kaushalvision.in', desc: 'Upload job datasets, NLP JD parsing & hiring gaps' },
  { role: 'Training Institute', email: 'institute@kaushalvision.in', desc: 'Course planning, batch capacity & certificate OCR' },
  { role: 'Student / Job Seeker', email: 'student@kaushalvision.in', desc: 'Emerging careers, Gujarat map & course finder' },
];

export const AuthPage: React.FC = () => {
  const { login, register } = useAuth();
  const navigate = useNavigate();
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [email, setEmail] = useState('admin@kaushalvision.in');
  const [password, setPassword] = useState('Kaushal@2026');
  const [fullName, setFullName] = useState('');
  const [roleName, setRoleName] = useState('student');
  const [organization, setOrganization] = useState('');
  const [stateVal, setStateVal] = useState('Gujarat');
  const [districtVal, setDistrictVal] = useState('Ahmedabad');
  const [error, setError] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setSubmitting(true);
    try {
      if (mode === 'login') {
        await login(email, password);
      } else {
        await register({
          email,
          full_name: fullName,
          password,
          role_name: roleName,
          organization,
          state: stateVal,
          district: districtVal,
        });
      }
      navigate('/dashboard');
    } catch (err: any) {
      setError(err.message || 'Authentication failed');
    } finally {
      setSubmitting(false);
    }
  };

  const quickDemoLogin = async (demoEmail: string) => {
    setError('');
    setSubmitting(true);
    try {
      await login(demoEmail, 'Kaushal@2026');
      navigate('/dashboard');
    } catch (err: any) {
      setError(err.message || 'Demo login failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#050B18] kv-grid-bg flex flex-col justify-center px-4 py-10">
      <div className="mx-auto w-full max-w-5xl grid grid-cols-1 lg:grid-cols-12 gap-6 items-stretch">
        {/* Left Auth Card */}
        <div className="lg:col-span-7 kv-glass rounded-3xl p-6 sm:p-8 border border-cyan-500/20">
          <div className="flex items-center justify-between mb-6">
            <Link to="/"><KaushalLogo /></Link>
            <Link to="/" className="text-xs text-slate-400 hover:text-cyan-300">← Back to Home</Link>
          </div>

          <div className="flex gap-2 rounded-xl bg-[#071124] p-1 border border-slate-800 mb-6">
            <button
              type="button"
              onClick={() => { setMode('login'); setError(''); }}
              className={`flex-1 rounded-lg py-2 text-xs sm:text-sm font-semibold transition ${
                mode === 'login' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
              }`}
            >
              <KeyRound className="inline h-4 w-4 mr-1.5" /> Sign In (JWT)
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setEmail(''); setPassword(''); setError(''); }}
              className={`flex-1 rounded-lg py-2 text-xs sm:text-sm font-semibold transition ${
                mode === 'register' ? 'bg-blue-600 text-white shadow' : 'text-slate-400 hover:text-white'
              }`}
            >
              <UserPlus className="inline h-4 w-4 mr-1.5" /> Create Account
            </button>
          </div>

          {error && (
            <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 text-xs text-rose-200">
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="space-y-4">
            {mode === 'register' && (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">Full Name</label>
                  <input required value={fullName} onChange={(e) => setFullName(e.target.value)} className="kv-input" placeholder="e.g. Meera Shah" />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1">User Role</label>
                  <select value={roleName} onChange={(e) => setRoleName(e.target.value)} className="kv-input">
                    <option value="student">Student / Job Seeker</option>
                    <option value="training_institute">Training Institute</option>
                    <option value="employer">Industry / Employer</option>
                    <option value="gov_analyst">Government / Policy Analyst</option>
                  </select>
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Email Address</label>
              <input required type="email" value={email} onChange={(e) => setEmail(e.target.value)} className="kv-input" placeholder="name@organization.in" />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1">Password</label>
              <input required type="password" minLength={6} value={password} onChange={(e) => setPassword(e.target.value)} className="kv-input" placeholder="Minimum 6 characters" />
            </div>

            {mode === 'register' && (
              <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                <input value={organization} onChange={(e) => setOrganization(e.target.value)} className="kv-input" placeholder="Organization (optional)" />
                <input value={stateVal} onChange={(e) => setStateVal(e.target.value)} className="kv-input" placeholder="State" />
                <input value={districtVal} onChange={(e) => setDistrictVal(e.target.value)} className="kv-input" placeholder="District" />
              </div>
            )}

            <button type="submit" disabled={submitting} className="kv-btn-primary w-full py-3">
              {submitting ? 'Authenticating...' : mode === 'login' ? 'Sign In to Dashboard' : 'Register & Enter Platform'}
              <ArrowRight className="h-4 w-4" />
            </button>
          </form>
        </div>

        {/* Right Demo Role Switcher */}
        <div className="lg:col-span-5 kv-card p-6 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-cyan-400 text-xs font-bold uppercase tracking-wider mb-2">
              <ShieldCheck className="h-4 w-4" /> 5-Role RBAC Evaluation Access
            </div>
            <h2 className="font-display text-lg font-bold text-white">One-Click Role Testing</h2>
            <p className="text-xs text-slate-400 mt-1 mb-4">
              Select any seeded role below (demo password: <code className="text-cyan-300">Kaushal@2026</code>) to inspect role-specific dashboards and permissions.
            </p>
            <div className="space-y-2.5">
              {DEMO_ACCOUNTS.map((acc) => (
                <button
                  key={acc.email}
                  type="button"
                  disabled={submitting}
                  onClick={() => quickDemoLogin(acc.email)}
                  className="w-full text-left rounded-xl border border-slate-700/70 bg-[#071124] p-3 hover:border-cyan-400/50 hover:bg-[#0B1A36] transition group"
                >
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-white group-hover:text-cyan-300">{acc.role}</span>
                    <span className="text-[11px] font-mono text-cyan-400">Login →</span>
                  </div>
                  <div className="text-[11px] text-slate-400 mt-0.5">{acc.desc}</div>
                </button>
              ))}
            </div>
          </div>
          <div className="mt-5 rounded-xl bg-blue-950/40 border border-blue-800/40 p-3 text-[11px] text-slate-300">
            Protected by JWT HS256 tokens, bcrypt password hashing, role-based API authorization, and persistent audit logs.
          </div>
        </div>
      </div>
    </div>
  );
};

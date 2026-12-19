import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  Bot,
  BrainCircuit,
  Building2,
  CheckCircle2,
  Cpu,
  Database,
  FileSearch,
  GraduationCap,
  LineChart as LineIcon,
  Mail,
  MapPin,
  ShieldCheck,
  Sparkles,
  TrendingUp,
  Users,
} from 'lucide-react';
import { Area, AreaChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiRequest } from '../lib/api';
import { KaushalLogo } from '../components/Logo';

export const LandingPage: React.FC = () => {
  const [preview, setPreview] = useState<any>(null);
  const [contactSent, setContactSent] = useState(false);
  const [contactForm, setContactForm] = useState({ name: '', email: '', org: '', message: '' });

  useEffect(() => {
    apiRequest('/dashboard/overview?state=Gujarat')
      .then((d) => setPreview(d))
      .catch(() => {});
  }, []);

  const handleContact = (e: React.FormEvent) => {
    e.preventDefault();
    setContactSent(true);
    setContactForm({ name: '', email: '', org: '', message: '' });
  };

  return (
    <div className="min-h-screen bg-[#050B18] kv-grid-bg text-slate-100">
      {/* Top Navbar */}
      <header className="sticky top-0 z-40 border-b border-slate-800/70 bg-[#050B18]/85 backdrop-blur-xl">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
          <KaushalLogo />
          <nav className="hidden md:flex items-center gap-7 text-sm font-medium text-slate-300">
            <a href="#capabilities" className="hover:text-cyan-400 transition">Capabilities</a>
            <a href="#aiml" className="hover:text-cyan-400 transition">AI/ML Engine</a>
            <a href="#how-it-works" className="hover:text-cyan-400 transition">How It Works</a>
            <a href="#users" className="hover:text-cyan-400 transition">Target Users</a>
            <a href="#contact" className="hover:text-cyan-400 transition">Contact</a>
          </nav>
          <div className="flex items-center gap-3">
            <Link to="/auth" className="kv-btn-secondary py-2 px-4 text-xs sm:text-sm">
              Login
            </Link>
            <Link to="/dashboard" className="kv-btn-primary py-2 px-4 text-xs sm:text-sm">
              Get Started <ArrowRight className="h-4 w-4" />
            </Link>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <section className="relative overflow-hidden pt-14 pb-20 sm:pt-20 sm:pb-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 gap-12 lg:grid-cols-12 lg:items-center">
            <div className="lg:col-span-6 space-y-6">
              <div className="inline-flex items-center gap-2 rounded-full border border-cyan-400/30 bg-cyan-500/10 px-3.5 py-1.5 text-xs font-semibold text-cyan-300">
                <Sparkles className="h-3.5 w-3.5" />
                Predict Skills. Empower Workforce. Shape India's Future.
              </div>
              <h1 className="font-display text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-[3.35rem] lg:leading-[1.1]">
                Understand Today's Workforce.{' '}
                <span className="bg-gradient-to-r from-blue-400 via-cyan-300 to-teal-300 bg-clip-text text-transparent">
                  Predict Tomorrow's Skills.
                </span>
              </h1>
              <p className="text-base sm:text-lg text-slate-300 leading-relaxed">
                <strong className="text-white">KaushalVision AI</strong> is an enterprise AI/ML labour market intelligence and skill demand–supply forecasting platform built for India's policy makers, training institutions, employers, and learners.
              </p>
              <div className="flex flex-wrap gap-3 pt-2">
                <Link to="/auth" className="kv-btn-primary px-6 py-3 text-sm">
                  Get Started Free <ArrowRight className="h-4 w-4" />
                </Link>
                <Link to="/india-map" className="kv-btn-secondary px-6 py-3 text-sm">
                  <MapPin className="h-4 w-4 text-cyan-400" />
                  Explore Gujarat & India Map
                </Link>
              </div>
              <div className="grid grid-cols-3 gap-4 pt-4 border-t border-slate-800/80">
                <div>
                  <div className="font-display text-2xl font-bold text-white">4 ML Models</div>
                  <div className="text-xs text-slate-400">LR, RF, XGBoost & ARIMA</div>
                </div>
                <div>
                  <div className="font-display text-2xl font-bold text-cyan-400">18 Hubs</div>
                  <div className="text-xs text-slate-400">Gujarat Featured Districts</div>
                </div>
                <div>
                  <div className="font-display text-2xl font-bold text-white">EN / HI / GU</div>
                  <div className="text-xs text-slate-400">Multilingual Kaushal AI</div>
                </div>
              </div>
            </div>

            {/* Live Intelligence Preview */}
            <div className="lg:col-span-6">
              <div className="kv-glass rounded-3xl p-5 sm:p-6 border border-cyan-500/25 relative">
                <div className="flex items-center justify-between mb-4">
                  <div>
                    <div className="text-xs font-semibold uppercase tracking-wider text-cyan-400">
                      Live Intelligence Preview • Gujarat Cluster
                    </div>
                    <div className="text-sm font-semibold text-white">
                      Demand vs. Skilled Workforce Trajectory
                    </div>
                  </div>
                  <span className="rounded-full bg-amber-500/15 border border-amber-400/30 px-2.5 py-0.5 text-[11px] font-medium text-amber-300">
                    Demo Dataset
                  </span>
                </div>

                <div className="grid grid-cols-3 gap-3 mb-4">
                  <div className="rounded-xl bg-[#071124] border border-slate-800 p-3">
                    <div className="text-[11px] text-slate-400">Predicted Demand</div>
                    <div className="font-display text-lg font-bold text-white">
                      {preview ? preview.kpis.predicted_job_demand.toLocaleString() : '52,800'}
                    </div>
                  </div>
                  <div className="rounded-xl bg-[#071124] border border-slate-800 p-3">
                    <div className="text-[11px] text-slate-400">Skilled Supply</div>
                    <div className="font-display text-lg font-bold text-cyan-300">
                      {preview ? preview.kpis.available_skilled_workforce.toLocaleString() : '25,850'}
                    </div>
                  </div>
                  <div className="rounded-xl bg-[#071124] border border-slate-800 p-3">
                    <div className="text-[11px] text-slate-400">Shortage Index</div>
                    <div className="font-display text-lg font-bold text-rose-400">
                      {preview ? `${preview.kpis.skill_shortage_index}%` : '51.0%'}
                    </div>
                  </div>
                </div>

                <div className="h-52 w-full rounded-xl bg-[#060F21] p-2 border border-slate-800/80">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={preview?.historical_trends || []}>
                      <defs>
                        <linearGradient id="landDem" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#06B6D4" stopOpacity={0.45} />
                          <stop offset="95%" stopColor="#06B6D4" stopOpacity={0} />
                        </linearGradient>
                      </defs>
                      <XAxis dataKey="period" stroke="#64748b" fontSize={10} />
                      <YAxis stroke="#64748b" fontSize={10} />
                      <Tooltip
                        contentStyle={{ backgroundColor: '#0B162C', borderColor: '#1e3a8a', fontSize: 12 }}
                      />
                      <Area type="monotone" dataKey="demand" stroke="#22D3EE" fill="url(#landDem)" strokeWidth={2} name="Job Demand" />
                      <Area type="monotone" dataKey="supply" stroke="#3B82F6" fill="transparent" strokeWidth={2} name="Workforce Supply" />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
                  <span>Featured: Ahmedabad • Surat • Vadodara • Rajkot</span>
                  <Link to="/forecasting" className="text-cyan-400 hover:text-cyan-300 font-semibold">
                    Launch Forecast Engine →
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section id="capabilities" className="py-16 border-t border-slate-800/60">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-12">
            <h2 className="font-display text-3xl font-bold text-white">Platform Capabilities</h2>
            <p className="mt-2 text-sm text-slate-400">
              End-to-end intelligence turning raw job postings and regional workforce data into actionable training decisions.
            </p>
          </div>
          <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {[
              { icon: TrendingUp, title: '1 / 3 / 5-Year Demand Forecasting', desc: 'Compare Linear Regression, Random Forest, XGBoost & ARIMA with real MAE, RMSE, and confidence bands.' },
              { icon: Sparkles, title: 'NLP Skill Extraction Engine', desc: 'Parse unstructured job descriptions with spaCy + TF-IDF to extract technical, soft skills & NSQF qualifications.' },
              { icon: MapPin, title: 'India Hyperlocal Leaflet Map', desc: 'Drill into state & district shortages with Gujarat (Ahmedabad, Surat, Vadodara, Rajkot) featured.' },
              { icon: AlertTriangle, title: 'Early Warning Skill Radar', desc: 'Detect surging emerging skills (Semiconductor, EV BMS, Green Hydrogen) before critical deficits hit.' },
              { icon: GraduationCap, title: 'Training Capacity Optimizer', desc: 'Pinpoint which courses to introduce, batches to expand, and districts requiring new ITI skill centres.' },
              { icon: FileSearch, title: 'OpenCV + OCR Verification', desc: 'Extract certificate credentials with mandatory human-in-the-loop verification—never auto-certifying skills.' },
            ].map((cap) => (
              <div key={cap.title} className="kv-card p-6 hover:border-cyan-500/40 transition">
                <div className="mb-4 inline-flex h-11 w-11 items-center justify-center rounded-xl bg-blue-600/15 border border-cyan-500/30 text-cyan-400">
                  <cap.icon className="h-5 w-5" />
                </div>
                <h3 className="font-display text-lg font-semibold text-white">{cap.title}</h3>
                <p className="mt-2 text-sm text-slate-400 leading-relaxed">{cap.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* AI/ML Stack & How It Works */}
      <section id="aiml" className="py-16 border-t border-slate-800/60 bg-[#040914]/70">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 grid grid-cols-1 lg:grid-cols-2 gap-10">
          <div>
            <h2 className="font-display text-2xl font-bold text-white mb-4">Transparent AI/ML Architecture</h2>
            <p className="text-sm text-slate-400 mb-6">
              Built with Explainable AI (XAI) and strict data provenance distinguishing verified, imported, sample, and simulated AI outputs.
            </p>
            <div className="space-y-3">
              {[
                { icon: Cpu, label: 'Time-Series & Ensemble Forecasting', val: 'Scikit-learn, XGBoost & Statsmodels ARIMA' },
                { icon: BrainCircuit, label: 'NLP Skill Taxonomy Pipeline', val: 'spaCy PhraseMatcher + TF-IDF Cosine Similarity' },
                { icon: FileSearch, label: 'Computer Vision & Document OCR', val: 'OpenCV Preprocessing + RapidOCR / Tesseract' },
                { icon: Bot, label: 'Multilingual Intelligence Assistant', val: 'English, Hindi (हिन्दी) & Gujarati (ગુજરાતી)' },
              ].map((row) => (
                <div key={row.label} className="flex items-center gap-3.5 rounded-xl border border-slate-800 bg-[#081226] p-3.5">
                  <row.icon className="h-5 w-5 text-cyan-400 shrink-0" />
                  <div>
                    <div className="text-sm font-semibold text-white">{row.label}</div>
                    <div className="text-xs text-slate-400">{row.val}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>

          <div id="how-it-works">
            <h2 className="font-display text-2xl font-bold text-white mb-4">How KaushalVision AI Works</h2>
            <div className="space-y-4">
              {[
                ['01. Ingest & Clean', 'Upload CSV/Excel job feeds or enter roles manually with automatic validation and duplicate hashing.'],
                ['02. Extract & Normalize', 'NLP maps unstructured descriptions into standardized NSQF technical & soft skills.'],
                ['03. Forecast & Compute Gaps', 'ML models project 1–5Y demand and calculate Skill Gap = Predicted Demand − Available Supply.'],
                ['04. Optimize & Act', 'Training Capacity Optimizer, PDF/CSV reports, and Kaushal AI guide district-level interventions.'],
              ].map(([step, desc]) => (
                <div key={step} className="rounded-xl border border-slate-800/90 bg-[#081226] p-4">
                  <div className="text-sm font-bold text-cyan-300">{step}</div>
                  <div className="mt-1 text-sm text-slate-300">{desc}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Key Benefits & Target Users */}
      <section id="users" className="py-16 border-t border-slate-800/60">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-10 items-start">
            <div>
              <h2 className="font-display text-2xl font-bold text-white mb-4">Designed for 5 Core Stakeholders</h2>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {[
                  { icon: ShieldCheck, role: 'Super Admin', desc: 'RBAC, data source governance, model accuracy & security audit logs.' },
                  { icon: LineIcon, role: 'Government / Policy Analyst', desc: 'District skill deficit intelligence, ITI expansion & policy reports.' },
                  { icon: Building2, role: 'Industry / Employer', desc: 'Bulk JD skill extraction, regional talent availability & hiring forecasts.' },
                  { icon: GraduationCap, role: 'Training Institute', desc: 'High-priority course planning, batch utilization & OCR certificate review.' },
                ].map((u) => (
                  <div key={u.role} className="kv-card p-4">
                    <u.icon className="h-5 w-5 text-cyan-400 mb-2" />
                    <div className="font-semibold text-white text-sm">{u.role}</div>
                    <div className="text-xs text-slate-400 mt-1">{u.desc}</div>
                  </div>
                ))}
              </div>
              <div className="mt-4 kv-card p-4 flex items-start gap-3">
                <Users className="h-5 w-5 text-blue-400 shrink-0 mt-0.5" />
                <div>
                  <div className="font-semibold text-white text-sm">Student / Job Seeker</div>
                  <div className="text-xs text-slate-400 mt-0.5">
                    Discover high-growth careers in your district, compare training courses, and verify qualification credentials.
                  </div>
                </div>
              </div>
            </div>

            {/* Key Benefits + Contact */}
            <div id="contact" className="kv-glass rounded-2xl p-6 border border-slate-700/60">
              <h2 className="font-display text-xl font-bold text-white mb-2">Key Benefits & Institutional Inquiries</h2>
              <ul className="space-y-2 text-xs text-slate-300 mb-5">
                <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Aligns ITI & NSDC curriculum with real district industrial demand.</li>
                <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Eliminates guesswork with explainable MAE/RMSE validated models.</li>
                <li className="flex items-center gap-2"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Ready for NCS, PLFS/MoSPI, e-Shram, SIDH & NQR integrations.</li>
              </ul>

              {contactSent ? (
                <div className="rounded-xl bg-emerald-500/15 border border-emerald-400/30 p-4 text-sm text-emerald-200">
                  Thank you! Your inquiry has been logged for the KaushalVision AI team.
                </div>
              ) : (
                <form onSubmit={handleContact} className="space-y-3">
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <input
                      required
                      value={contactForm.name}
                      onChange={(e) => setContactForm({ ...contactForm, name: e.target.value })}
                      placeholder="Full Name"
                      className="kv-input"
                    />
                    <input
                      required
                      type="email"
                      value={contactForm.email}
                      onChange={(e) => setContactForm({ ...contactForm, email: e.target.value })}
                      placeholder="Official Email"
                      className="kv-input"
                    />
                  </div>
                  <input
                    value={contactForm.org}
                    onChange={(e) => setContactForm({ ...contactForm, org: e.target.value })}
                    placeholder="Department / Institute / Company"
                    className="kv-input"
                  />
                  <textarea
                    required
                    rows={2}
                    value={contactForm.message}
                    onChange={(e) => setContactForm({ ...contactForm, message: e.target.value })}
                    placeholder="Tell us about your regional workforce analytics needs..."
                    className="kv-input"
                  />
                  <button type="submit" className="kv-btn-primary w-full">
                    <Mail className="h-4 w-4" /> Send Inquiry
                  </button>
                </form>
              )}
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-800/80 py-6 text-center text-xs text-slate-500">
        © 2026 KaushalVision AI — AI-Enabled Labour Market Intelligence & Skill Demand–Supply Forecasting Engine
      </footer>
    </div>
  );
};

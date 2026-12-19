import React from 'react';

export const KaushalLogo: React.FC<{ compact?: boolean }> = ({ compact = false }) => {
  return (
    <div className="flex items-center gap-2.5 select-none">
      <div className="relative flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-blue-600 via-blue-500 to-cyan-400 p-[1px] shadow-lg shadow-cyan-500/25">
        <div className="flex h-full w-full items-center justify-center rounded-[11px] bg-[#061024]">
          <svg viewBox="0 0 36 36" className="h-6 w-6" fill="none">
            <path
              d="M6 26L14 17L19 21L29 10"
              stroke="url(#kvGrad)"
              strokeWidth="2.8"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            <path
              d="M23 10H29V16"
              stroke="#22D3EE"
              strokeWidth="2.6"
              strokeLinecap="round"
              strokeLinejoin="round"
            />
            <circle cx="14" cy="17" r="2.2" fill="#38BDF8" />
            <circle cx="19" cy="21" r="2.2" fill="#2563EB" />
            <circle cx="6" cy="26" r="2.2" fill="#60A5FA" />
            <defs>
              <linearGradient id="kvGrad" x1="6" y1="26" x2="29" y2="10" gradientUnits="userSpaceOnUse">
                <stop stopColor="#3B82F6" />
                <stop offset="1" stopColor="#22D3EE" />
              </linearGradient>
            </defs>
          </svg>
        </div>
      </div>
      {!compact && (
        <div className="leading-tight">
          <div className="font-display text-base font-bold tracking-tight text-white">
            KAUSHAL<span className="text-cyan-400">VISION</span>{' '}
            <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-bold uppercase tracking-wider text-cyan-300 border border-cyan-400/30">
              AI
            </span>
          </div>
          <div className="text-[10px] font-medium tracking-wide text-slate-400">
            Workforce Intelligence Engine
          </div>
        </div>
      )}
    </div>
  );
};

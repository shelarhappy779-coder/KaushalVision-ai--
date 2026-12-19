import React, { useState } from 'react';
import { Bot, Globe, Send, User as UserIcon } from 'lucide-react';
import { apiRequest } from '../lib/api';

interface ChatMsg {
  role: 'user' | 'assistant';
  text: string;
  meta?: string;
}

const QUICK_PROMPTS = [
  { lang: 'en', label: 'Which skills are growing in Ahmedabad?' },
  { lang: 'en', label: 'What jobs may be in demand in Gujarat?' },
  { lang: 'en', label: 'Which industries have skill shortages?' },
  { lang: 'en', label: 'What should students learn for future jobs?' },
  { lang: 'hi', label: 'गुजरात में कौन से प्रशिक्षण पाठ्यक्रम शुरू करने चाहिए?' },
  { lang: 'gu', label: 'અમદાવાદમાં કયા કૌશલ્યોની માંગ વધી રહી છે?' },
];

export const AssistantPage: React.FC = () => {
  const [language, setLanguage] = useState<'auto' | 'en' | 'hi' | 'gu'>('auto');
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: 'assistant',
      text: 'Namaste! I am **KAUSHAL AI**, your multilingual workforce intelligence assistant (English, हिन्दी, ગુજરાતી). Ask me about district skill shortages, emerging skills in Gujarat, or recommended training courses.',
      meta: 'Grounded in KaushalVision AI Database',
    },
  ]);

  const sendMessage = async (msgText?: string, forcedLang?: 'auto' | 'en' | 'hi' | 'gu') => {
    const query = (msgText ?? input).trim();
    if (!query) return;
    setMessages((prev) => [...prev, { role: 'user', text: query }]);
    if (!msgText) setInput('');
    setLoading(true);
    try {
      const res = await apiRequest('/tools/assistant/chat', {
        method: 'POST',
        body: JSON.stringify({ message: query, language: forcedLang || language }),
      });
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          text: res.reply,
          meta: `Language: ${res.language.toUpperCase()} • ${res.engine}`,
        },
      ]);
    } catch (err: any) {
      setMessages((prev) => [...prev, { role: 'assistant', text: `Error: ${err.message}` }]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-5 max-w-5xl mx-auto">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="font-display text-2xl font-bold text-white flex items-center gap-2">
            <Bot className="h-6 w-6 text-cyan-400" /> KAUSHAL AI Assistant
          </h1>
          <p className="text-sm text-slate-400 mt-0.5">
            Multilingual intelligence assistant (English, Hindi, Gujarati) grounded directly in platform data.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Globe className="h-4 w-4 text-cyan-400" />
          <select value={language} onChange={(e) => setLanguage(e.target.value as any)} className="kv-input w-44 py-2">
            <option value="auto">Auto-Detect Language</option>
            <option value="en">English</option>
            <option value="hi">हिन्दी (Hindi)</option>
            <option value="gu">ગુજરાતી (Gujarati)</option>
          </select>
        </div>
      </div>

      {/* Quick Prompts */}
      <div className="flex flex-wrap gap-2">
        {QUICK_PROMPTS.map((qp) => (
          <button
            key={qp.label}
            onClick={() => sendMessage(qp.label, qp.lang as any)}
            className="rounded-xl border border-slate-700/80 bg-[#071124] px-3 py-1.5 text-xs text-cyan-200 hover:border-cyan-400 transition"
          >
            {qp.label}
          </button>
        ))}
      </div>

      {/* Chat Box */}
      <div className="kv-card flex flex-col h-[500px]">
        <div className="flex-1 overflow-y-auto p-5 space-y-4">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex gap-3 ${m.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              {m.role === 'assistant' && (
                <div className="h-8 w-8 rounded-xl bg-cyan-500/20 border border-cyan-400/30 flex items-center justify-center shrink-0">
                  <Bot className="h-4 w-4 text-cyan-300" />
                </div>
              )}
              <div
                className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap leading-relaxed ${
                  m.role === 'user'
                    ? 'bg-blue-600 text-white'
                    : 'bg-[#071124] border border-slate-800 text-slate-200'
                }`}
              >
                <div>{m.text}</div>
                {m.meta && <div className="mt-2 text-[10px] text-cyan-400/80 border-t border-slate-800 pt-1">{m.meta}</div>}
              </div>
              {m.role === 'user' && (
                <div className="h-8 w-8 rounded-xl bg-blue-600/30 border border-blue-400/30 flex items-center justify-center shrink-0">
                  <UserIcon className="h-4 w-4 text-blue-200" />
                </div>
              )}
            </div>
          ))}
          {loading && <div className="text-xs text-cyan-400 animate-pulse">Kaushal AI is querying platform intelligence...</div>}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="border-t border-slate-800 p-3 flex gap-2"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask in English, हिन्दी, or ગુજરાતી..."
            className="kv-input flex-1"
          />
          <button type="submit" disabled={loading || !input.trim()} className="kv-btn-primary px-5">
            <Send className="h-4 w-4" /> Send
          </button>
        </form>
      </div>
    </div>
  );
};

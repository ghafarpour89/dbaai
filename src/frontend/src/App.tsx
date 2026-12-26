import React, { useEffect, useState } from 'react';
import { BarChart3, ClipboardCheck, Database, MessageSquareText, Shield } from 'lucide-react';
import { api } from './api';
import { EvalDashboardTab } from './components/EvalDashboardTab';
import { KnowledgeTab } from './components/KnowledgeTab';
import { QueryTab } from './components/QueryTab';
import { UserEvalTab } from './components/UserEvalTab';
import type { HealthInfo, LlmMode, UserRole } from './types';

type TabKey = 'query' | 'knowledge' | 'eval' | 'user_eval';

const ROLE_OPTIONS: { value: UserRole; label: string; color: string }[] = [
  { value: 'public', label: 'عمومی (public)', color: 'bg-sky-100 text-sky-800 border-sky-300' },
  { value: 'product_team', label: 'تیم محصول (product_team)', color: 'bg-indigo-100 text-indigo-800 border-indigo-300' },
  { value: 'executive_only', label: 'مدیران ارشد (executive_only)', color: 'bg-amber-100 text-amber-800 border-amber-300' },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabKey>('query');
  const [role, setRole] = useState<UserRole>('product_team');
  const [llmMode, setLlmMode] = useState<LlmMode>('extractive_offline');
  const [health, setHealth] = useState<HealthInfo | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => setHealth(null));
  }, []);

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Executive Header */}
      <header className="bg-slate-900 text-white border-b border-slate-800 sticky top-0 z-20">
        <div className="max-w-7xl mx-auto px-4 py-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <span className="bg-indigo-500 text-white text-xs font-extrabold px-2.5 py-0.5 rounded-lg ltr-num">
                DBA · DSR MVP v1.0
              </span>
              <h1 className="text-base md:text-lg font-extrabold">
                دستیار مستند و تحلیلی پایش صندوق‌ها و تحلیل رقبا (آی‌بی‌شاپ)
              </h1>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              دانشکدگان مدیریت دانشگاه تهران · Hybrid RAG فارسی + موتور محاسباتی قطعی پایتون + Pre-Retrieval RBAC
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            {/* LLM Mode Selector */}
            <select
              value={llmMode}
              onChange={(e) => setLlmMode(e.target.value as LlmMode)}
              className="bg-slate-800 border border-slate-700 text-slate-100 text-xs rounded-xl px-3 py-2"
            >
              <option value="extractive_offline">حالت آفلاین استخراجی (قطعی / هزینه صفر)</option>
              <option value="economy_api">مدل اقتصادی API (در صورت تنظیم .env)</option>
              <option value="premium_api">مدل پیشرفته API (در صورت تنظیم .env)</option>
            </select>

            {/* Health Pill */}
            <div className="flex items-center gap-1.5 text-xs bg-slate-800 border border-slate-700 px-3 py-2 rounded-xl">
              <span className={`w-2 h-2 rounded-full ${health ? 'bg-emerald-400' : 'bg-rose-400'}`} />
              <span>{health ? `بک‌اند فعال (${health.documents_count} سند)` : 'بک‌اند قطع'}</span>
            </div>
          </div>
        </div>

        {/* RBAC Role Switcher Bar (F04) */}
        <div className="bg-slate-800/80 border-t border-slate-700/70">
          <div className="max-w-7xl mx-auto px-4 py-2.5 flex flex-wrap items-center justify-between gap-3">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-xs text-slate-300 font-bold flex items-center gap-1.5">
                <Shield className="w-4 h-4 text-emerald-400" />
                نقش کاربری فعال (Pre-Retrieval RBAC):
              </span>
              {ROLE_OPTIONS.map((opt) => (
                <button
                  key={opt.value}
                  onClick={() => setRole(opt.value)}
                  className={`px-3 py-1 rounded-full text-xs font-bold border transition ${
                    role === opt.value
                      ? opt.color
                      : 'bg-slate-900/60 text-slate-300 border-slate-700 hover:border-slate-500'
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
            <span className="text-[11px] text-slate-400 ltr-num">Local-Only · API :8100 · UI :5178</span>
          </div>
        </div>
      </header>

      {/* Navigation Tabs */}
      <div className="max-w-7xl mx-auto px-4 pt-5">
        <nav className="flex flex-wrap gap-2 border-b border-slate-200 pb-3 mb-6">
          {(
            [
              ['query', 'پرسش و تحلیل مستند (F01–F05)', MessageSquareText],
              ['knowledge', 'مخزن دانش و جدول بنچمارک (F06)', Database],
              ['eval', 'داشبورد ارزیابی، خط مبنا و Ablation (F07)', BarChart3],
              ['user_eval', 'ارزیابی کاربری ۵ دقیقه‌ای (T06)', ClipboardCheck],
            ] as const
          ).map(([key, label, Icon]) => (
            <button
              key={key}
              onClick={() => setActiveTab(key)}
              className={`px-4 py-2.5 rounded-xl text-xs font-bold flex items-center gap-2 transition ${
                activeTab === key
                  ? 'bg-indigo-600 text-white shadow-sm'
                  : 'bg-white text-slate-700 border border-slate-200 hover:bg-slate-100'
              }`}
            >
              <Icon className="w-4 h-4" />
              {label}
            </button>
          ))}
        </nav>

        <main className="pb-12">
          {activeTab === 'query' && <QueryTab role={role} llmMode={llmMode} />}
          {activeTab === 'knowledge' && <KnowledgeTab role={role} />}
          {activeTab === 'eval' && <EvalDashboardTab />}
          {activeTab === 'user_eval' && <UserEvalTab />}
        </main>
      </div>
    </div>
  );
}

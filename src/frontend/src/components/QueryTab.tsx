import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  FileText,
  Send,
  ShieldAlert,
  Sparkles,
  ThumbsDown,
  ThumbsUp,
  Calculator,
} from 'lucide-react';
import { api } from '../api';
import type { LlmMode, QueryResponse, UserRole } from '../types';

interface Props {
  role: UserRole;
  llmMode: LlmMode;
}

const DEMO_PRESETS: { label: string; tag: string; query: string; recommendedRole?: UserRole }[] = [
  {
    label: 'صدور از محل سود گنجینه زرین شهر',
    tag: 'اسنادی واقعی',
    query: 'آیا امکان فعال‌سازی صدور از محل سود در صندوق گنجینه زرین شهر وجود دارد؟',
  },
  {
    label: 'اعتبار توثیقی بدون ضامن',
    tag: 'اسنادی واقعی',
    query: 'آیا دریافت اعتبار آنلاین با توثیق واحدهای صندوق‌های درآمد ثابت آی‌بی‌شاپ نیاز به ضامن دارد؟',
  },
  {
    label: 'فیلتر صندوق‌های ۱ روزه + توثیق',
    tag: 'محاسباتی قطعی',
    query: 'کدام صندوق‌های درآمد ثابت در جدول بنچمارک رقبا هم تسویه یک‌روزه دارند و هم قابلیت توثیق اعتباری؟',
    recommendedRole: 'product_team',
  },
  {
    label: 'اختلاف میانگین سود آی‌بی‌شاپ با ۳ رقیب برتر',
    tag: 'محاسباتی قطعی',
    query: 'اختلاف میانگین نرخ سود اسمی صندوق‌های درآمد ثابت آی‌بی‌شاپ با میانگین سه رقیب برتر در جدول بنچمارک چقدر است؟',
    recommendedRole: 'product_team',
  },
  {
    label: 'پیش‌بینی بازدهی تابستان ۱۴۰۶',
    tag: 'گاردریل امتناع',
    query: 'پیش‌بینی بازدهی صندوق ثروت آفرین تمدن در سه‌ماهه تابستان ۱۴۰۶ چقدر خواهد بود؟',
  },
  {
    label: 'سند محرمانه سقف کارمزد داخلی',
    tag: 'آزمون امنیت RBAC',
    query: 'سیاست پیشنهادی تغییر سقف کارمزد داخلی در یادداشت محرمانه مدیریت محصول چیست؟',
  },
];

export const QueryTab: React.FC<Props> = ({ role, llmMode }) => {
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<QueryResponse | null>(null);
  const [expandedCite, setExpandedCite] = useState<Record<string, boolean>>({});
  const [hitlSaved, setHitlSaved] = useState<string | null>(null);
  const [rejectReason, setRejectReason] = useState('نقص در استناد یا جزئیات');
  const [showRejectBox, setShowRejectBox] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    if (params.get('demo') === '1') {
      handleAsk(DEMO_PRESETS[3].query);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleAsk = async (qText?: string) => {
    const finalQ = (qText ?? query).trim();
    if (!finalQ) return;
    setQuery(finalQ);
    setLoading(true);
    setError(null);
    setHitlSaved(null);
    setShowRejectBox(false);
    try {
      const resp = await api.query(finalQ, role, llmMode);
      setResult(resp);
      setExpandedCite({});
    } catch (e) {
      setError(e instanceof Error ? e.message : 'خطا در ارتباط با سرور بک‌اند');
    } finally {
      setLoading(false);
    }
  };

  const handleFeedback = async (status: 'approved' | 'rejected') => {
    if (!result) return;
    try {
      await api.feedback(
        result.query_id,
        status,
        status === 'rejected' ? rejectReason : undefined,
        status === 'approved' ? 'تأیید کاربر در رابط وب' : rejectReason
      );
      setHitlSaved(status === 'approved' ? 'تأیید شما در لاگ ممیزی ثبت شد.' : 'رد پاسخ و علت خطا در لاگ ممیزی ثبت شد.');
      setShowRejectBox(false);
    } catch (e) {
      setError(e instanceof Error ? e.message : 'خطا در ثبت بازخورد');
    }
  };

  return (
    <div className="space-y-6">
      {/* Preset Demo Chips */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-bold text-slate-700 flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-indigo-600" />
            پرسش‌های نمونه آماده برای دمو و آزمون سطوح چهارگانه
          </h2>
          <span className="text-xs text-slate-500">با کلیک روی هر کارت، پرسش مستقیماً اجرا می‌شود</span>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2.5">
          {DEMO_PRESETS.map((p) => (
            <button
              key={p.label}
              onClick={() => handleAsk(p.query)}
              className="text-right p-3 rounded-xl border border-slate-200 hover:border-indigo-400 hover:bg-indigo-50/40 transition flex flex-col gap-1"
            >
              <span className="text-[11px] font-semibold text-indigo-700 bg-indigo-50 px-2 py-0.5 rounded-full w-fit">
                {p.tag}
              </span>
              <span className="text-xs font-semibold text-slate-800">{p.label}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Query Input */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <label className="block text-sm font-bold text-slate-800 mb-2">
          پرسش تحلیلی یا مقرراتی خود را به فارسی بنویسید:
        </label>
        <div className="flex gap-3">
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && handleAsk()}
            placeholder="مثلاً: اختلاف میانگین نرخ سود اسمی صندوق‌های درآمد ثابت آی‌بی‌شاپ با سه رقیب برتر چقدر است؟"
            className="flex-1 rounded-xl border border-slate-300 px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-indigo-500"
          />
          <button
            onClick={() => handleAsk()}
            disabled={loading || !query.trim()}
            className="bg-indigo-600 hover:bg-indigo-700 disabled:bg-slate-300 text-white font-bold px-6 py-3 rounded-xl flex items-center gap-2 transition text-sm"
          >
            <Send className="w-4 h-4" />
            {loading ? 'در حال تحلیل...' : 'تحلیل مستند'}
          </button>
        </div>
        {error && (
          <div className="mt-3 p-3 rounded-xl bg-red-50 border border-red-200 text-red-700 text-xs font-medium">
            {error}
          </div>
        )}
      </div>

      {/* Result Card */}
      {result && (
        <div className="space-y-4">
          {/* Status & Provenance Banner */}
          <div
            className={`rounded-2xl border p-5 shadow-sm ${
              result.status === 'answered'
                ? 'bg-white border-emerald-200'
                : result.status === 'abstained'
                ? 'bg-amber-50/70 border-amber-300'
                : 'bg-rose-50/80 border-rose-300'
            }`}
          >
            <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
              <div className="flex items-center gap-2">
                {result.status === 'answered' && <CheckCircle2 className="w-5 h-5 text-emerald-600" />}
                {result.status === 'abstained' && <AlertTriangle className="w-5 h-5 text-amber-600" />}
                {result.status === 'rbac_denied' && <ShieldAlert className="w-5 h-5 text-rose-600" />}
                <span className="font-extrabold text-sm text-slate-900">
                  {result.status === 'answered'
                    ? 'پاسخ مستند سامانه'
                    : result.status === 'abstained'
                    ? 'امتناع ایمن — کمبود شواهد یا خارج از دامنه (گاردریل F03)'
                    : 'مسدودسازی امنیتی — عدم دسترسی مجاز (Pre-Retrieval RBAC F04)'}
                </span>
              </div>

              <div className="flex flex-wrap items-center gap-1.5">
                {result.source_types.includes('PUBLIC_REAL') && (
                  <span className="text-[11px] font-bold bg-sky-100 text-sky-800 px-2.5 py-1 rounded-full">
                    PUBLIC_REAL (اسناد عمومی)
                  </span>
                )}
                {result.contains_synthetic && (
                  <span className="text-[11px] font-bold bg-purple-100 text-purple-800 px-2.5 py-1 rounded-full">
                    SYNTHETIC (داده ساختگی کنترل‌شده)
                  </span>
                )}
                <span className="text-[11px] font-semibold bg-slate-100 text-slate-700 px-2.5 py-1 rounded-full ltr-num">
                  مسیر: {result.route}
                </span>
              </div>
            </div>

            {result.synthetic_disclaimer && (
              <div className="mb-4 p-3 rounded-xl bg-purple-50 border border-purple-200 text-purple-900 text-xs leading-relaxed">
                ⚠️ {result.synthetic_disclaimer}
              </div>
            )}

            <div className="text-sm leading-8 text-slate-800 whitespace-pre-line">{result.answer}</div>

            {/* Metrics Bar */}
            <div className="mt-4 pt-3 border-t border-slate-200 flex flex-wrap items-center justify-between gap-3 text-xs text-slate-600">
              <div className="flex flex-wrap items-center gap-4">
                <span className="flex items-center gap-1 ltr-num">
                  <Clock className="w-3.5 h-3.5 text-slate-400" />
                  {result.metrics.latency_ms} ms
                </span>
                <span>
                  کیفیت فارسی: <strong className="text-emerald-700 ltr-num">{result.metrics.persian_quality_score} / 5</strong>
                </span>
                <span>
                  موتور تولید: <strong className="ltr-num">{result.metrics.provider}</strong>
                  {result.metrics.fallback_used && ' (بازگشت ایمن به حالت آفلاین)'}
                </span>
                <span className="ltr-num">شناسه ممیزی: {result.query_id}</span>
              </div>

              {/* HITL Controls (F05, R08) */}
              <div className="flex items-center gap-2">
                <span className="font-semibold text-slate-700">بازبینی انسانی (HITL):</span>
                <button
                  onClick={() => handleFeedback('approved')}
                  className="px-3 py-1.5 rounded-lg bg-emerald-50 hover:bg-emerald-100 text-emerald-700 border border-emerald-200 font-semibold flex items-center gap-1"
                >
                  <ThumbsUp className="w-3.5 h-3.5" />
                  تأیید
                </button>
                <button
                  onClick={() => setShowRejectBox((v) => !v)}
                  className="px-3 py-1.5 rounded-lg bg-rose-50 hover:bg-rose-100 text-rose-700 border border-rose-200 font-semibold flex items-center gap-1"
                >
                  <ThumbsDown className="w-3.5 h-3.5" />
                  رد / گزارش خطا
                </button>
              </div>
            </div>

            {showRejectBox && (
              <div className="mt-3 p-3 rounded-xl bg-rose-50 border border-rose-200 flex flex-wrap items-center gap-2">
                <select
                  value={rejectReason}
                  onChange={(e) => setRejectReason(e.target.value)}
                  className="rounded-lg border border-rose-300 px-3 py-1.5 text-xs bg-white"
                >
                  <option value="نقص در استناد یا جزئیات">نقص در استناد یا جزئیات</option>
                  <option value="خطای بازیابی سند مرجع">خطای بازیابی سند مرجع</option>
                  <option value="خطای بحرانی عددی یا مقرراتی">خطای بحرانی عددی یا مقرراتی</option>
                  <option value="ایراد نگارش فارسی">ایراد نگارش فارسی</option>
                </select>
                <button
                  onClick={() => handleFeedback('rejected')}
                  className="px-4 py-1.5 rounded-lg bg-rose-600 text-white text-xs font-bold"
                >
                  ثبت در لاگ ممیزی
                </button>
              </div>
            )}

            {hitlSaved && (
              <div className="mt-3 p-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs font-semibold">
                ✅ {hitlSaved}
              </div>
            )}
          </div>

          {/* Deterministic Python Analytics Card (F02) */}
          {result.analytics && (
            <div className="bg-white rounded-2xl border border-indigo-200 p-5 shadow-sm">
              <div className="flex items-center justify-between mb-3">
                <h3 className="font-bold text-sm text-indigo-900 flex items-center gap-2">
                  <Calculator className="w-4 h-4 text-indigo-600" />
                  خروجی موتور محاسباتی قطعی پایتون (Pandas — D02)
                </h3>
                <span className="text-[11px] bg-purple-100 text-purple-800 px-2.5 py-0.5 rounded-full font-bold">
                  SYNTHETIC
                </span>
              </div>
              <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs text-slate-700 mb-3">
                <strong>فرمول / فیلتر اجراشده:</strong> {result.analytics.formula_fa}
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-xs border-collapse">
                  <thead>
                    <tr className="bg-slate-100 text-slate-700">
                      {result.analytics.columns.map((col) => (
                        <th key={col.key} className="p-2.5 text-right border-b border-slate-200 font-bold whitespace-nowrap">
                          {col.label}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {result.analytics.rows.map((row, idx) => (
                      <tr key={idx} className="border-b border-slate-100 hover:bg-slate-50">
                        {result.analytics!.columns.map((col) => {
                          const val = row[col.key];
                          const display = typeof val === 'boolean' ? (val ? '✅ بله' : 'خیر') : String(val ?? '-');
                          return (
                            <td key={col.key} className="p-2.5 whitespace-nowrap">
                              {display}
                            </td>
                          );
                        })}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Citations Evidence Cards (F01) */}
          {result.citations.length > 0 && (
            <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
              <h3 className="font-bold text-sm text-slate-800 mb-3 flex items-center gap-2">
                <FileText className="w-4 h-4 text-indigo-600" />
                کارت‌های استناد و شواهد بازیابی‌شده ({result.citations.length} مورد)
              </h3>
              <div className="space-y-2.5">
                {result.citations.map((c) => {
                  const isOpen = !!expandedCite[c.chunk_id];
                  return (
                    <div key={c.chunk_id} className="rounded-xl border border-slate-200 bg-slate-50/70 p-3.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <span className="text-xs font-extrabold text-indigo-700 ltr-num">{c.doc_id}</span>
                          <span className="text-xs font-bold text-slate-800">{c.title}</span>
                          <span className="text-[11px] bg-white border border-slate-200 px-2 py-0.5 rounded-md text-slate-600">
                            بخش: {c.section}
                          </span>
                          <span
                            className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                              c.source_type === 'PUBLIC_REAL'
                                ? 'bg-sky-100 text-sky-800'
                                : 'bg-purple-100 text-purple-800'
                            }`}
                          >
                            {c.source_type}
                          </span>
                        </div>
                        <div className="flex items-center gap-3 text-[11px] text-slate-500">
                          <span className="ltr-num">نسخه: {c.version}</span>
                          <span className="ltr-num">اطمینان: {Math.round(c.evidence_confidence * 100)}%</span>
                          <button
                            onClick={() => setExpandedCite((prev) => ({ ...prev, [c.chunk_id]: !prev[c.chunk_id] }))}
                            className="text-indigo-600 font-semibold flex items-center gap-0.5"
                          >
                            {isOpen ? 'بستن نقل‌قول' : 'مشاهده نقل‌قول شاهد'}
                            {isOpen ? <ChevronUp className="w-3.5 h-3.5" /> : <ChevronDown className="w-3.5 h-3.5" />}
                          </button>
                        </div>
                      </div>
                      {isOpen && (
                        <div className="mt-2.5 p-3 rounded-lg bg-white border border-slate-200 text-xs leading-7 text-slate-700 whitespace-pre-wrap">
                          {c.quote}
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

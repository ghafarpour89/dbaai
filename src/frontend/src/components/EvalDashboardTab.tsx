import React, { useEffect, useState } from 'react';
import { Activity, BarChart3, CheckCircle2, RefreshCw, ShieldCheck } from 'lucide-react';
import { api } from '../api';
import type { AuditLogItem, EvalSummaryResponse } from '../types';

const RUN_LABELS: Record<string, string> = {
  MVP_v1_0_frozen: 'نسخه نهایی MVP (v1.0-frozen)',
  B1_bm25_only: 'خط مبنا B1 (BM25 خام)',
  Ablation_no_dense_rrf: 'حذف برداری + RRF',
  Ablation_no_python_engine: 'حذف موتور پایتون',
  Ablation_no_guardrail: 'حذف گاردریل امتناع',
  Ablation_no_persian_prep: 'حذف نرمال‌ساز/جدول',
};

export const EvalDashboardTab: React.FC = () => {
  const [summary, setSummary] = useState<EvalSummaryResponse | null>(null);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);

  const loadData = () => {
    api.evalSummary().then(setSummary).catch(() => setSummary(null));
    api.auditLogs(25).then((res) => setLogs(res.logs)).catch(() => setLogs([]));
  };

  useEffect(() => {
    loadData();
  }, []);

  return (
    <div className="space-y-6">
      {/* SHA-256 Lock Header */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-extrabold text-slate-800 flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-indigo-600" />
            نتایج زنده ارزیابی مستقل قفل‌شده (۶۰ پرسش — T02 تا T05)
          </h2>
          <p className="text-xs text-slate-500 mt-1">
            این داشبورد مستقیماً خروجی واقعی <code className="ltr-num">eval_results_summary.json</code> را نمایش می‌دهد.
          </p>
        </div>
        <div className="flex items-center gap-2">
          {summary?.locked_sha256_verified && (
            <span className="text-xs font-bold bg-emerald-50 text-emerald-700 border border-emerald-200 px-3 py-1.5 rounded-xl flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4" />
              قفل SHA-256 تأییدشده
            </span>
          )}
          <button
            onClick={loadData}
            className="px-3 py-1.5 rounded-xl border border-slate-200 hover:bg-slate-50 text-xs font-semibold flex items-center gap-1"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            به‌روزرسانی
          </button>
        </div>
      </div>

      {/* Main Comparison Table */}
      {summary?.available && summary.runs ? (
        <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm overflow-x-auto">
          <table className="w-full text-xs border-collapse">
            <thead>
              <tr className="bg-slate-100 text-slate-700">
                <th className="p-2.5 text-right border-b">پیکربندی سامانه</th>
                <th className="p-2.5 text-center border-b">Recall@5</th>
                <th className="p-2.5 text-center border-b">MRR</th>
                <th className="p-2.5 text-center border-b">وفاداری استناد</th>
                <th className="p-2.5 text-center border-b">صحت عددی</th>
                <th className="p-2.5 text-center border-b">امتناع</th>
                <th className="p-2.5 text-center border-b">نشت RBAC</th>
                <th className="p-2.5 text-center border-b">خطای بحرانی ↓</th>
                <th className="p-2.5 text-center border-b">کیفیت فارسی</th>
                <th className="p-2.5 text-center border-b">p95 (ms)</th>
              </tr>
            </thead>
            <tbody>
              {Object.entries(summary.runs).map(([k, r]) => {
                const isMvp = k === 'MVP_v1_0_frozen';
                return (
                  <tr key={k} className={`border-b border-slate-100 ${isMvp ? 'bg-emerald-50/70 font-bold' : ''}`}>
                    <td className="p-2.5">{RUN_LABELS[k] || k}</td>
                    <td className="p-2.5 text-center ltr-num">{r.recall_at_5}</td>
                    <td className="p-2.5 text-center ltr-num">{r.mrr}</td>
                    <td className="p-2.5 text-center ltr-num">{r.citation_faithfulness_pct}%</td>
                    <td className="p-2.5 text-center ltr-num">{r.numerical_accuracy_pct}%</td>
                    <td className="p-2.5 text-center ltr-num">{r.abstention_accuracy_pct}%</td>
                    <td className="p-2.5 text-center ltr-num">{r.rbac_leak_rate_pct}%</td>
                    <td className={`p-2.5 text-center ltr-num ${r.critical_error_rate_pct <= 2 ? 'text-emerald-700' : 'text-rose-700'}`}>
                      {r.critical_error_rate_pct}%
                    </td>
                    <td className="p-2.5 text-center ltr-num">{r.persian_quality_avg} / 5</td>
                    <td className="p-2.5 text-center ltr-num">{r.latency_p95_ms}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          <div className="mt-3 text-[11px] text-slate-500 flex flex-wrap justify-between gap-2">
            <span>هش قفل مجموعه آزمون: <code className="ltr-num">{summary.locked_sha256}</code></span>
            <span>وضعیت مقایسه API زنده (B2 و اقتصادی/پیشرفته): <code className="ltr-num">{summary.live_llm_status}</code></span>
          </div>
        </div>
      ) : (
        <div className="p-6 bg-amber-50 border border-amber-200 rounded-2xl text-xs text-amber-800">
          خروجی ارزیابی قفل‌شده هنوز تولید نشده است. اسکریپت <code className="ltr-num">python -m src.eval.run_locked_eval</code> را اجرا کنید.
        </div>
      )}

      {/* Live SQLite Audit Logs */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <h3 className="text-sm font-extrabold text-slate-800 mb-3 flex items-center gap-2">
          <Activity className="w-4 h-4 text-indigo-600" />
          لاگ ممیزی زنده و بازخوردهای انسانی (SQLite Audit Log — R08)
        </h3>
        {logs.length === 0 ? (
          <p className="text-xs text-slate-500">هنوز تعاملی ثبت نشده است.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="bg-slate-100 text-slate-700">
                  <th className="p-2 text-right border-b">شناسه</th>
                  <th className="p-2 text-right border-b">نقش</th>
                  <th className="p-2 text-right border-b">پرسش</th>
                  <th className="p-2 text-center border-b">وضعیت</th>
                  <th className="p-2 text-center border-b">تأخیر (ms)</th>
                  <th className="p-2 text-center border-b">وضعیت HITL</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.id} className="border-b border-slate-100">
                    <td className="p-2 ltr-num text-indigo-700">{l.query_id}</td>
                    <td className="p-2 ltr-num">{l.user_role}</td>
                    <td className="p-2 max-w-xs truncate">{l.query_text}</td>
                    <td className="p-2 text-center ltr-num">{l.status}</td>
                    <td className="p-2 text-center ltr-num">{l.latency_ms}</td>
                    <td className="p-2 text-center">
                      {l.hitl_status === 'approved' ? (
                        <span className="inline-flex items-center gap-1 text-emerald-700 font-bold">
                          <CheckCircle2 className="w-3.5 h-3.5" /> تأیید
                        </span>
                      ) : l.hitl_status === 'rejected' ? (
                        <span className="text-rose-700 font-bold">رد ({l.hitl_error_category || 'خطا'})</span>
                      ) : (
                        <span className="text-slate-400">در انتظار</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};

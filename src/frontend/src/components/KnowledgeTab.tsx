import React, { useEffect, useState } from 'react';
import { Database, FileText, Lock, Table } from 'lucide-react';
import { api } from '../api';
import type { DocumentSummary, UserRole } from '../types';

interface Props {
  role: UserRole;
}

export const KnowledgeTab: React.FC<Props> = ({ role }) => {
  const [docs, setDocs] = useState<DocumentSummary[]>([]);
  const [totalCorpus, setTotalCorpus] = useState(0);
  const [selectedDoc, setSelectedDoc] = useState<DocumentSummary | null>(null);
  const [benchmarkRows, setBenchmarkRows] = useState<Record<string, unknown>[]>([]);
  const [benchmarkBlocked, setBenchmarkBlocked] = useState<string | null>(null);

  useEffect(() => {
    api.documents(role).then((d) => {
      setDocs(d.documents);
      setTotalCorpus(d.total_corpus);
      setSelectedDoc(null);
    });
    api
      .benchmark(role)
      .then((b) => {
        setBenchmarkRows(b.rows);
        setBenchmarkBlocked(null);
      })
      .catch((err) => {
        setBenchmarkRows([]);
        setBenchmarkBlocked(err instanceof Error ? err.message : 'عدم دسترسی');
      });
  }, [role]);

  return (
    <div className="space-y-6">
      {/* Document Catalog */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-extrabold text-slate-800 flex items-center gap-2">
            <Database className="w-4 h-4 text-indigo-600" />
            شناسنامه مخزن اسناد مجاز برای نقش فعلی ({docs.length} از {totalCorpus} سند)
          </h2>
          <span className="text-xs text-slate-500">با تغییر نقش در نوار بالا، اسناد محرمانه به‌صورت زنده فیلتر می‌شوند</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {docs.map((doc) => (
            <button
              key={doc.doc_id}
              onClick={() => setSelectedDoc(doc)}
              className={`text-right p-3.5 rounded-xl border transition ${
                selectedDoc?.doc_id === doc.doc_id
                  ? 'border-indigo-500 bg-indigo-50/40'
                  : 'border-slate-200 hover:border-indigo-300'
              }`}
            >
              <div className="flex items-center justify-between gap-2 mb-1">
                <span className="text-xs font-extrabold text-indigo-700 ltr-num">{doc.doc_id}</span>
                <div className="flex gap-1.5">
                  <span
                    className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                      doc.source_type === 'PUBLIC_REAL'
                        ? 'bg-sky-100 text-sky-800'
                        : 'bg-purple-100 text-purple-800'
                    }`}
                  >
                    {doc.source_type}
                  </span>
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded-full bg-slate-100 text-slate-700 ltr-num">
                    {doc.access_level}
                  </span>
                </div>
              </div>
              <div className="text-xs font-bold text-slate-800">{doc.title}</div>
              <div className="text-[11px] text-slate-500 mt-1">
                نسخه: {doc.version} | تاریخ اعتبار: {doc.effective_date} | قطعات: {doc.chunk_count}
              </div>
            </button>
          ))}
        </div>

        {selectedDoc && (
          <div className="mt-4 p-4 rounded-xl bg-slate-50 border border-slate-200">
            <h3 className="text-xs font-extrabold text-slate-800 mb-3 flex items-center gap-1.5">
              <FileText className="w-4 h-4 text-indigo-600" />
              پیش‌نمایش قطعات ساختارمند سند: {selectedDoc.title}
            </h3>
            <div className="space-y-2 max-h-72 overflow-y-auto">
              {selectedDoc.chunks.map((c) => (
                <div key={c.chunk_id} className="p-3 bg-white rounded-lg border border-slate-200 text-xs">
                  <div className="flex justify-between text-[11px] text-slate-500 mb-1">
                    <span className="font-bold text-indigo-700 ltr-num">{c.chunk_id}</span>
                    <span>نوع قطعه: {c.chunk_type === 'table' ? 'جدول حفظ‌شده' : 'متن'}</span>
                  </div>
                  <div className="whitespace-pre-wrap leading-6 text-slate-700">{c.text}</div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>

      {/* Benchmark Table (RBAC Protected) */}
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-extrabold text-slate-800 flex items-center gap-2">
            <Table className="w-4 h-4 text-purple-600" />
            جدول ساختاریافته بنچمارک صندوق‌ها و رقبا (SYN-BENCH-01 — داده ساختگی)
          </h2>
          <span className="text-[11px] font-bold bg-purple-100 text-purple-800 px-2.5 py-0.5 rounded-full">
            SYNTHETIC · product_team
          </span>
        </div>

        {benchmarkBlocked ? (
          <div className="p-6 rounded-xl bg-rose-50 border border-rose-200 text-center space-y-2">
            <Lock className="w-7 h-7 text-rose-600 mx-auto" />
            <div className="text-sm font-bold text-rose-800">{benchmarkBlocked}</div>
            <p className="text-xs text-rose-700">
              برای مشاهده این جدول، نقش کاربری را در نوار بالای صفحه به «تیم محصول (product_team)» یا «مدیران ارشد» تغییر دهید.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs border-collapse">
              <thead>
                <tr className="bg-slate-100 text-slate-700">
                  <th className="p-2.5 text-right border-b">شناسه</th>
                  <th className="p-2.5 text-right border-b">نام صندوق</th>
                  <th className="p-2.5 text-right border-b">پلتفرم</th>
                  <th className="p-2.5 text-right border-b">نوع</th>
                  <th className="p-2.5 text-center border-b">سود اسمی (%)</th>
                  <th className="p-2.5 text-center border-b">سود مؤثر (%)</th>
                  <th className="p-2.5 text-center border-b">AUM (همت)</th>
                  <th className="p-2.5 text-center border-b">تسویه (روز)</th>
                  <th className="p-2.5 text-center border-b">کارمزد مدیریت</th>
                  <th className="p-2.5 text-center border-b">توثیق</th>
                </tr>
              </thead>
              <tbody>
                {benchmarkRows.map((r, i) => (
                  <tr key={i} className={`border-b border-slate-100 ${r.is_ibshop ? 'bg-indigo-50/40 font-semibold' : ''}`}>
                    <td className="p-2 ltr-num">{String(r.fund_id)}</td>
                    <td className="p-2">{String(r.fund_name)}</td>
                    <td className="p-2">{String(r.platform)}</td>
                    <td className="p-2">{String(r.fund_type)}</td>
                    <td className="p-2 text-center ltr-num">{String(r.annual_yield_pct)}%</td>
                    <td className="p-2 text-center ltr-num">{String(r.effective_yield_pct)}%</td>
                    <td className="p-2 text-center ltr-num">{String(r.aum_hemmat)}</td>
                    <td className="p-2 text-center ltr-num">{String(r.redemption_days)}</td>
                    <td className="p-2 text-center ltr-num">{String(r.management_fee_pct)}%</td>
                    <td className="p-2 text-center">{r.collateral_credit ? '✅' : '—'}</td>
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

import React, { useEffect, useState } from 'react';
import { ClipboardCheck, Download, Play, Square, Save } from 'lucide-react';
import { api } from '../api';

const TASKS = [
  { id: 'TASK-01', title: 'بررسی صدور از محل سود و نقش ضامن نقدشوندگی گنجینه زرین شهر (اسنادی)' },
  { id: 'TASK-02', title: 'تفاوت پیش‌نیاز کد بورسی و کارمزد صندوق طلای تابش با صدور و ابطالی (اسنادی)' },
  { id: 'TASK-03', title: 'شناسایی صندوق‌های درآمد ثابت با تسویه یک‌روزه + توثیق اعتباری (محاسباتی)' },
  { id: 'TASK-04', title: 'محاسبه اختلاف میانگین نرخ سود اسمی آی‌بی‌شاپ با ۳ رقیب برتر (محاسباتی)' },
];

export const UserEvalTab: React.FC = () => {
  const [evaluatorCode, setEvaluatorCode] = useState('P01');
  const [evaluatorRole, setEvaluatorRole] = useState('مدیر محصول / همتای DBA');
  const [orderGroup, setOrderGroup] = useState<'A_manual_first' | 'B_mvp_first'>('A_manual_first');
  const [durations, setDurations] = useState<Record<string, number>>({
    'TASK-01': 0,
    'TASK-02': 0,
    'TASK-03': 0,
    'TASK-04': 0,
  });
  const [runningTask, setRunningTask] = useState<string | null>(null);
  const [startTs, setStartTs] = useState<number>(0);

  const [likert, setLikert] = useState({
    likert_trust: 5,
    likert_citation: 5,
    likert_speed: 5,
    likert_persian: 5,
    likert_overall: 5,
  });
  const [comment, setComment] = useState('');
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [sessions, setSessions] = useState<Record<string, unknown>[]>([]);

  const loadSessions = () => {
    api.listUserEvals().then((res) => setSessions(res.sessions)).catch(() => setSessions([]));
  };

  useEffect(() => {
    loadSessions();
  }, []);

  const toggleTimer = (taskId: string) => {
    if (runningTask === taskId) {
      const elapsed = Math.round(((Date.now() - startTs) / 1000) * 10) / 10;
      setDurations((prev) => ({ ...prev, [taskId]: Math.round((prev[taskId] + elapsed) * 10) / 10 }));
      setRunningTask(null);
    } else {
      setRunningTask(taskId);
      setStartTs(Date.now());
    }
  };

  const handleSave = async () => {
    const taskPayload = TASKS.map((t, idx) => {
      const isManual = orderGroup === 'A_manual_first' ? idx < 2 : idx >= 2;
      return {
        task_id: t.id,
        method: isManual ? 'B0_manual' : 'MVP',
        duration_seconds: durations[t.id] || 0,
        completed: true,
        accuracy_self_check: true,
      };
    });
    const res = await api.submitUserEval({
      evaluator_code: evaluatorCode,
      evaluator_role: evaluatorRole,
      order_group: orderGroup,
      tasks: taskPayload,
      ...likert,
      qualitative_comment: comment,
    });
    if (res.ok) {
      setSavedMsg(`نشست ارزیابی ${evaluatorCode} با موفقیت در SQLite ثبت شد.`);
      loadSessions();
    }
  };

  const handleExportJson = () => {
    const blob = new Blob([JSON.stringify(sessions, null, 2)], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = 't06_user_eval_sessions.json';
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      <div className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-sm font-extrabold text-slate-800 flex items-center gap-2">
            <ClipboardCheck className="w-4 h-4 text-indigo-600" />
            حالت ارزیابی کاربری ۵ دقیقه‌ای در برابر جست‌وجوی دستی (T06 — توازن ترتیب)
          </h2>
          <button
            onClick={handleExportJson}
            className="px-3 py-1.5 rounded-xl bg-slate-100 hover:bg-slate-200 text-xs font-bold flex items-center gap-1.5"
          >
            <Download className="w-3.5 h-3.5" />
            خروجی JSON نتایج ({sessions.length})
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">کد ارزیاب (ناشناس)</label>
            <input
              value={evaluatorCode}
              onChange={(e) => setEvaluatorCode(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">سمت / نقش ارزیاب</label>
            <input
              value={evaluatorRole}
              onChange={(e) => setEvaluatorRole(e.target.value)}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs"
            />
          </div>
          <div>
            <label className="block text-xs font-bold text-slate-600 mb-1">گروه توازن ترتیب (Counterbalancing)</label>
            <select
              value={orderGroup}
              onChange={(e) => setOrderGroup(e.target.value as 'A_manual_first' | 'B_mvp_first')}
              className="w-full rounded-xl border border-slate-300 px-3 py-2 text-xs bg-white"
            >
              <option value="A_manual_first">گروه A: وظیفه ۱–۲ دستی (B0)، وظیفه ۳–۴ با MVP</option>
              <option value="B_mvp_first">گروه B: وظیفه ۱–۲ با MVP، وظیفه ۳–۴ دستی (B0)</option>
            </select>
          </div>
        </div>

        {/* Tasks & Stopwatch */}
        <div className="space-y-2">
          {TASKS.map((t, idx) => {
            const isManual = orderGroup === 'A_manual_first' ? idx < 2 : idx >= 2;
            const isRunning = runningTask === t.id;
            return (
              <div key={t.id} className="p-3 rounded-xl border border-slate-200 bg-slate-50 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className={`text-[11px] font-bold px-2 py-0.5 rounded-full ${isManual ? 'bg-amber-100 text-amber-800' : 'bg-emerald-100 text-emerald-800'}`}>
                    {isManual ? 'روش دستی B0' : 'سامانه MVP'}
                  </span>
                  <span className="text-xs font-semibold text-slate-800">{t.id}: {t.title}</span>
                </div>
                <div className="flex items-center gap-2">
                  <input
                    type="number"
                    step="0.5"
                    value={durations[t.id]}
                    onChange={(e) => setDurations((prev) => ({ ...prev, [t.id]: Number(e.target.value) }))}
                    className="w-20 text-center rounded-lg border border-slate-300 px-2 py-1 text-xs ltr-num"
                  />
                  <span className="text-[11px] text-slate-500">ثانیه</span>
                  <button
                    onClick={() => toggleTimer(t.id)}
                    className={`px-3 py-1 rounded-lg text-xs font-bold flex items-center gap-1 text-white ${
                      isRunning ? 'bg-rose-600' : 'bg-indigo-600'
                    }`}
                  >
                    {isRunning ? <Square className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                    {isRunning ? 'توقف' : 'زمان‌سنج'}
                  </button>
                </div>
              </div>
            );
          })}
        </div>

        {/* Likert 1-5 */}
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 pt-2">
          {(
            [
              ['likert_trust', 'اعتمادپذیری'],
              ['likert_citation', 'شفافیت استناد'],
              ['likert_speed', 'کاهش زمان'],
              ['likert_persian', 'کیفیت فارسی'],
              ['likert_overall', 'رضایت کلی'],
            ] as const
          ).map(([key, label]) => (
            <div key={key} className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-center">
              <div className="text-xs font-bold text-slate-700 mb-1.5">{label} (۱ تا ۵)</div>
              <select
                value={likert[key]}
                onChange={(e) => setLikert((prev) => ({ ...prev, [key]: Number(e.target.value) }))}
                className="rounded-lg border border-slate-300 px-3 py-1 text-xs bg-white ltr-num"
              >
                {[5, 4, 3, 2, 1].map((v) => (
                  <option key={v} value={v}>
                    {v}
                  </option>
                ))}
              </select>
            </div>
          ))}
        </div>

        <textarea
          value={comment}
          onChange={(e) => setComment(e.target.value)}
          rows={2}
          placeholder="نظر کیفی، پیشنهاد اصلاح یا خطای مشاهده‌شده..."
          className="w-full rounded-xl border border-slate-300 p-3 text-xs"
        />

        <div className="flex items-center justify-between">
          <button
            onClick={handleSave}
            className="bg-emerald-600 hover:bg-emerald-700 text-white font-bold px-5 py-2.5 rounded-xl text-xs flex items-center gap-2"
          >
            <Save className="w-4 h-4" />
            ثبت نهایی نشست ارزیابی در SQLite
          </button>
          {savedMsg && <span className="text-xs font-bold text-emerald-700">✅ {savedMsg}</span>}
        </div>
      </div>
    </div>
  );
};

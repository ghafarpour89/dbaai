# HANDOFF.md — وضعیت زنده پروژه و انتقال شیفت

## کارت شناسنامه انتقال شیفت
- **نام پروژه:** `DBA` — دستیار مستند و تحلیلی پایش صندوق‌ها و تحلیل رقبا (مطالعه موردی: شرکت آی‌بی‌شاپ)
- **مالک و تگ محیط (`Owner · Tag`):** `Personal (Alireza) · Academic (UT DBA) · Local`
- **حالت استقرار (`Deployment Mode`):** `Local-Only` *(پورت بک‌اند `localhost:8100` | فرانت‌اند `localhost:5178` — مطلقاً بدون اتصال به سرور شرکتی (محرمانه / غیرمجاز))*
- **تاریخ و ساعت ثبت:** ۶ دی ۱۴۰۵ — ساعت ۱۶:۵۵ (`2026-12-27 16:55 +03:30`)
- **سیستم فعلی:** `iBshop` (`TIBSITE02CLIENT` — همگام با لپ‌تاپ `ALIREZA-PC` از طریق Dropbox و GitHub)
- **وضعیت کلی:** **تمام ۴ مایلستون تکمیل‌شده + پروپوزال `v2` آماده ارسال + مخزن عمومی GitHub متصل و پوش‌شده + محیط لوکال `TIBSITE02CLIENT` آماده**

---

## ۱. کارهای انجام‌شده در این نشست (۶ دی ۱۴۰۵)
- ✅ **بازطراحی رسمی و ویرایش محتوایی پروپوزال (`v2`):** بازنگری ۶ مورد محتوایی (هم‌ترازی جدول ۶ با ۳۸ قطعه و ۲۱ ستون، افزودن آزمون چهارم Ablation، تصریح امنیت بدون `exec/eval`، نام‌های فرضی بی‌نام‌سازی‌شده رقبا، `Python 3.11+` و حذف عبارات آسیب‌پذیر BiDi)، بازطراحی نمودارهای `fig1`/`fig2` با فونت `DanaFaNum` و تولید `Proposal_Alireza_Ghaffarpour_DSR_v2.docx/.pdf` (**۱۵ صفحه A4**، جلد اختصاصی، ۱۳ جدول Booktabs، مراجع APA چپ‌چین، ممیزی خودکار و بررسی چشمی ۰ خطا؛ `v1` دست‌نخورده حفظ شد).
- ✅ **پاک‌سازی امنیتی و انتشار عمومی روی GitHub (`origin`):** حذف IP سرور شرکتی از اسناد و اسکریپت‌های ممیزی، خارج‌سازی ۷ فایل مرجع دارای حق نشر/کش از Git عمومی در `.gitignore` (حفظ کامل روی Dropbox)، بررسی `0` نشت حساس و پوش کامیت تمیز `f6bc2dc` روی `https://github.com/ghafarpour89/dbaai.git`.
- ✅ **آماده‌سازی کامل محیط لوکال `TIBSITE02CLIENT`:** ساخت `.venv`، نصب `requirements.txt`، نصب پکیج‌های فرانت‌اند (`npm.cmd install`) و بیلد تولید (`tsc -b && vite build` در `4.92s`) با اعمال `com.dropbox.ignored = 1` پیش و پس از نصب.
- ✅ **پاک‌سازی دیتابیس `T06`:** حذف ۶ ردیف تستی `TEST-P99` از `user_eval_sessions` در `data/runtime/dba_audit.sqlite3` (`0` نشست تستی باقی‌مانده).
- ✅ **پایه مایلستون‌های ۱ تا ۴ (از نشست قبلی):** `MVP v1.0-frozen`، مخزن پاکسازی‌شده `۱۹ سند / ۳۸ قطعه / ۱۵ صندوق`، `locked_test_set` ۶۰ سؤالی (`SHA-256`)، پایان‌نامه ۶ فصلی `v1` (`۳۶ صفحه`)، اسلاید ۱۸گانه و راهنمای ۲۵ سؤال دفاع.

---

## ۲. وضعیت تست‌ها و ممیزی‌های تأییدشده
- **آزمون نرم‌افزاری `pytest` (`T01`):** `19/19` قبول (`100%`).
- **تست زنده `localhost:8100` (`scripts/verify_sprint2.py`):** `LIVE_SMOKE_TEST=PASS` (health, doc_rag, analytics, abstain, rbac, benchmark 403/200, eval_summary) و `FORBIDDEN_TERMS_AUDIT=PASS` (`0 hits`).
- **ارزیابی قفل‌شده ۶۰ سؤالی (`MVP v1.0-frozen` vs `B1`):** `Recall@5=1.0`, `MRR=0.9889`, `Faithfulness=97.28%`, `Numerical=100%`, `Abstention=100%`, `RBAC Leak=0%`, **`Critical Error=0%` (در برابر `56.67%` در `B1`)**, `Persian=5.0/5`, `p95=78.12ms`.
- **ممیزی اسناد رسمی و کانتینر:** `verify_proposal_docx.py PASS` (`v2`: ۱۵ صفحه A4، ۱۳/۱۳ جدول، ۰ خطا، بررسی چشمی تمام صفحات PDF)، `verify_thesis_docx.py PASS` (۳۶ صفحه، ۰ خطا)، `docker compose config --quiet` معتبر، بیلد فرانت‌اند `tsc -b && vite build` با ۰ خطا.
- **حفاظت Dropbox:** صفت `com.dropbox.ignored = 1` روی `.venv`، `src\frontend\node_modules` و `src\frontend\dist` تأیید شد.

---

## ۳. موانع و موارد باز (Open Items)
1. **ارسال پروپوزال `v2` به دکتر موسویان:** فایل [Proposal_Alireza_Ghaffarpour_DSR_v2.pdf](file:///c:/Users/iBshop/Dropbox/Github/DBA/docs/01_proposal/Proposal_Alireza_Ghaffarpour_DSR_v2.pdf) و متن [email_to_dr_mousavian.md](file:///c:/Users/iBshop/Dropbox/Github/DBA/docs/01_proposal/email_to_dr_mousavian.md) نهایی و آماده ارسال هستند.
2. **بازطراحی کامل رابط کاربری (`src/frontend/`):** بازطراحی UI در سطح محصول واقعی فین‌تک (الهام‌گیری از رفرنس‌های ارسالی با مرورگر و حذف حس کلیشه‌ای AI) و جایگزینی اسکرین‌شات جدید `fig5`.
3. **ارزیابی کاربری میدانی (`T06`):** زیرساخت آماده و دیتابیس تمیز (`0` ردیف تستی) است؛ جمع‌آوری ۳ تا ۵ نشست ارزیابی واقعی باقی مانده است.
4. **مقایسه API زنده (`--with-llm`):** با تهیه یک کلید رایگان Gemini یا رپر ایرانی (پس از یادآوری به علیرضا)، دستور `python -m src.eval.run_locked_eval --with-llm` اجرا و نتایج به فصل ۵ اضافه می‌شود.
5. **نهایی‌سازی پایان‌نامه `v2` و بوت‌کمپ ۱روزه دفاع:** بازطراحی بصری پایان‌نامه با درج نتایج `T06`، `--with-llm` و `fig5` جدید، به‌روزرسانی فهرست مطالب Word و تمرین کامل ۱روزه ارائه و پرسش‌وپاسخ دفاع.

---

## ۴. ۳ تسک اولویت‌دار بعدی (برای نشست بعدی در خانه یا روی همین سیستم)
1. **ارسال پروپوزال `v2` و شروع بازطراحی UI فین‌تک:** ارسال [Proposal_Alireza_Ghaffarpour_DSR_v2.pdf](file:///c:/Users/iBshop/Dropbox/Github/DBA/docs/01_proposal/Proposal_Alireza_Ghaffarpour_DSR_v2.pdf) به دکتر موسویان و انتخاب تم روشن/تاریک + بررسی رفرنس‌های UI (Dribbble / CollectUI / Pinterest / Figma) با Browser برای بازطراحی کامل `src/frontend/`.
2. **اجرای ارزیابی کاربری ۵ دقیقه‌ای (`T06`) و تست API زنده (`--with-llm`):** اجرای ۳ تا ۵ نشست واقعی در تب چهارم UI (روی `localhost:5178`) و تهیه کلید API اقتصادی/رایگان برای اجرای `run_locked_eval --with-llm`.
3. **نهایی‌سازی مایلستون ۴ (`Thesis v2` + بوت‌کمپ ۱روزه دفاع):** تزریق نتایج `T06`، `--with-llm` و اسکرین‌شات UI جدید در پایان‌نامه بازطراحی‌شده و اسلایدهای دفاع، و اجرای شبیه‌سازی کامل جلسه دفاع (مرور ۱۸ اسلاید + دموی ۹۰ ثانیه‌ای + پرسش‌وپاسخ چالشی).

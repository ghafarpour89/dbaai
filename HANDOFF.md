# HANDOFF.md — وضعیت زنده پروژه و انتقال شیفت

## کارت شناسنامه انتقال شیفت
- **نام پروژه:** `DBA` — دستیار مستند و تحلیلی پایش صندوق‌ها و تحلیل رقبا (مطالعه موردی: شرکت آی‌بی‌شاپ)
- **مالک و تگ محیط (`Owner · Tag`):** `Personal (Alireza) · Academic (UT DBA) · Local`
- **حالت استقرار (`Deployment Mode`):** `Local-Only` *(پورت بک‌اند `localhost:8100` | فرانت‌اند `localhost:5178` — مطلقاً بدون اتصال به سرور شرکتی (محرمانه / غیرمجاز))*
- **تاریخ و ساعت ثبت:** ۶ دی ۱۴۰۵ — ساعت ۱۶:۴۵ (`2026-12-27 16:45 +03:30`)
- **سیستم فعلی:** `iBshop` (`TIBSITE02CLIENT` — همگام با لپ‌تاپ `ALIREZA-PC` از طریق Dropbox)
- **وضعیت کلی:** **۱۰۰٪ تکمیل (تمام ۴ مایلستون / اسپرینت‌های ۱ تا ۳ + بازطراحی رسمی پروپوزال نسخه `v2`)**

---

## ۱. کارهای انجام‌شده در این نشست (اسپرینت‌های ۱ تا ۳ + ارتقای پروپوزال `v2`)
- ✅ **مایلستون ۱ (فاز ۰–۲ — پروپوزال رسمی `v2`):** قفل دامنه بر مسیر الف+ (مطابق بازخورد دکتر موسویان)، مرور ۱۳ مقاله علمی راستی‌آزمایی‌شده، بازطراحی نمودارهای فارسی `fig1`/`fig2` با فونت `DanaFaNum`، بازنگری محتوایی (۶ بهبود مستند) و بازطراحی کامل بصری پروپوزال رسمی در سطح دکترا دانشگاه تهران (`Proposal_Alireza_Ghaffarpour_DSR_v2.docx/.pdf` — **۱۵ صفحه A4**، ۱۳ جدول Booktabs، جلد اختصاصی، هدر/پاورقی رسمی، مراجع APA چپ‌چین، ۰ خطا) در کنار حفظ نسخه پایه `v1` و متن ایمیل ارسال به استاد راهنما.
- ✅ **مایلستون ۲ (فاز ۳ — داده و بنچمارک قفل‌شده):** تدوین راهنمای مصاحبه، نیازمندی‌های `R01–R08`، فرهنگ داده، سیاست ضدنشت، ساخت خط لوله نرمال‌ساز و قطعه‌بندی جدول‌محور فارسی (`۱۹ سند`: ۱۰ `PUBLIC_REAL` + ۹ `SYNTHETIC`، `۳۸ قطعه`، ۴/۴ جدول سالم، جدول بنچمارک ۱۵ صندوق × ۲۱ ستون) و قفل‌سازی `dev_set.json` (۲۰ سؤال) و `locked_test_set.json` (۶۰ سؤال با هش `SHA-256`).
- ✅ **مایلستون ۳ (فاز ۴–۵ — MVP و ارزیابی مستقل):** پیاده‌سازی بک‌اند FastAPI (`8100`) با Hybrid RAG، موتور محاسباتی قطعی Pandas (بدون `exec`/`eval`)، `Pre-Retrieval RBAC`، گاردریل، `Multi-Provider LLM Router` و SQLite Audit Log؛ پیاده‌سازی فرانت‌اند فارسی RTL (`5178`) با ۴ تب (از جمله ارزیابی کاربری ۵ دقیقه‌ای `T06`)؛ اجرای ارزیابی تکوینی (`v0.9-dev → v1.0-frozen`)، ارزیابی قفل‌شده ۶۰ سؤالی در برابر `B1` و ۴ آزمون Ablation، تحلیل خطا و نمودارهای ۳۰۰ DPI (`fig3`/`fig4`).
- ✅ **مایلستون ۴ (فاز ۶–۷ — بازتولید، پایان‌نامه ۶ فصلی و دفاع):** ساخت `Dockerfile.backend`، `src/frontend/Dockerfile`، `docker-compose.yml`، `requirements.txt` و `README.md`؛ ثبت اسکرین‌شات زنده MVP (`fig5`)؛ ساخت و ممیزی پایان‌نامه ۶ فصلی رسمی (`۳۶ صفحه`، ۱۷/۱۷ جدول، ۵/۵ شکل، ۸,۹۹۳ واژه، ۰ خطا)؛ ساخت اسلاید ۱۸گانه دفاع (`.html`/`.pdf`)، راهنمای ۲۵ سؤال دفاع و چک‌لیست تحویل.

---

## ۲. وضعیت تست‌ها و ممیزی‌های تأییدشده
- **آزمون نرم‌افزاری `pytest` (`T01`):** `19/19` قبول (`100%`).
- **تست زنده `localhost:8100` (`scripts/verify_sprint2.py`):** `LIVE_SMOKE_TEST=PASS` (health, doc_rag, analytics, abstain, rbac, benchmark 403/200, eval_summary) و `FORBIDDEN_TERMS_AUDIT=PASS` (`0 hits`).
- **ارزیابی قفل‌شده ۶۰ سؤالی (`MVP v1.0-frozen` vs `B1`):** `Recall@5=1.0`, `MRR=0.9889`, `Faithfulness=97.28%`, `Numerical=100%`, `Abstention=100%`, `RBAC Leak=0%`, **`Critical Error=0%` (در برابر `56.67%` در `B1`)**, `Persian=5.0/5`, `p95=78.12ms`.
- **ممیزی اسناد رسمی و کانتینر:** `verify_proposal_docx.py PASS` (`v2`: ۱۵ صفحه A4، ۱۳/۱۳ جدول، ۰ خطا، بررسی چشمی تمام صفحات PDF)، `verify_thesis_docx.py PASS` (۳۶ صفحه، ۰ خطا)، `docker compose config --quiet` معتبر، بیلد فرانت‌اند `tsc -b && vite build` با ۰ خطا.
- **حفاظت Dropbox:** صفت `com.dropbox.ignored = 1` روی `.venv`، `src\frontend\node_modules` و `src\frontend\dist` تأیید شد.

---

## ۳. موانع و موارد باز (Open Items)
1. **مخزن ریموت GitHub (`origin`):** متصل به مخزن عمومی `https://github.com/ghafarpour89/dbaai.git` (فایل‌های مرجع دارای حق نشر در `docs/00_references/` فقط روی Dropbox نگهداری و از Git عمومی مستثنا شده‌اند).
2. **ارزیابی کاربری میدانی (`T06`):** زیرساخت ۵ دقیقه‌ای در تب چهارم UI آماده است، اما ثبت داده ۳ تا ۵ ارزیاب واقعی پیش از دفاع باقی مانده است.
3. **مقایسه API زنده (`--with-llm` — اختیاری):** کلید API در `.env` قرار داده نشده است؛ پس از افزودن کلید رایگان Gemini یا رپر ایرانی، با یک دستور قابل اجراست.

---

## ۴. ۳ تسک اولویت‌دار بعدی (برای نشست یا سیستم بعدی)
1. **ارسال پروپوزال `v2` و اتصال ریموت GitHub:** ارسال [Proposal_Alireza_Ghaffarpour_DSR_v2.docx](file:///c:/Users/iBshop/Dropbox/Github/DBA/docs/01_proposal/Proposal_Alireza_Ghaffarpour_DSR_v2.docx) و [Proposal_Alireza_Ghaffarpour_DSR_v2.pdf](file:///c:/Users/iBshop/Dropbox/Github/DBA/docs/01_proposal/Proposal_Alireza_Ghaffarpour_DSR_v2.pdf) با متن [email_to_dr_mousavian.md](file:///c:/Users/iBshop/Dropbox/Github/DBA/docs/01_proposal/email_to_dr_mousavian.md) به دکتر موسویان، و اتصال مخزن گیت‌هاب شخصی با `git remote add origin <URL>` و `git push -u origin master`.
2. **اجرای ارزیابی کاربری ۵ دقیقه‌ای (`T06`) و به‌روزرسانی فهرست مطالب Word:** پاک‌سازی ۵ ردیف تستی `TEST-P99` از SQLite، اجرای سامانه لوکال (`8100`/`5178`) برای جمع‌آوری ۳ تا ۵ نشست ارزیابی واقعی در تب چهارم، و زدن `References → Update Table` در فایل [Thesis_Alireza_Ghaffarpour_DSR_v1.docx](file:///c:/Users/iBshop/Dropbox/Github/DBA/docs/04_thesis_defense/Thesis_Alireza_Ghaffarpour_DSR_v1.docx).
3. **تمرین جلسه دفاع و (اختیاری) اجرای `--with-llm`:** مرور اسلایدهای [Defense_Alireza_Ghaffarpour_DSR_v1.pdf](file:///c:/Users/iBshop/Dropbox/Github/DBA/docs/04_thesis_defense/Defense_Alireza_Ghaffarpour_DSR_v1.pdf)، دموی زنده ۹۰ ثانیه‌ای و راهنمای ۲۵ سؤال [defense_qa_playbook.md](file:///c:/Users/iBshop/Dropbox/Github/DBA/docs/04_thesis_defense/defense_qa_playbook.md) (و در صورت تهیه کلید API، اجرای `python -m src.eval.run_locked_eval --with-llm`).

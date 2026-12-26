# دستیار مستند و تحلیلی پایش صندوق‌های سرمایه‌گذاری و تحلیل رقبا (مطالعه موردی: آی‌بی‌شاپ)

**Design, Implementation, and Evaluation of a Grounded Analytical Assistant for Investment Fund Monitoring and Competitor Benchmarking for Product Managers (Case Study: iBshop)**

- **دانشجو:** علیرضا غفارپور — دوره عالی مدیریت کسب‌وکار (DBA) گرایش هوش مصنوعی در کسب‌وکار
- **مؤسسه:** دانشکدگان مدیریت دانشگاه تهران (سامانه آموزش‌های تخصصی مدیران — PostMBA)
- **استاد راهنما:** دکتر علی موسویان | **استاد مشاور:** دکتر ایوب محمدیان
- **روش پژوهش:** پژوهش علم طراحی (**DSR** — Hevner et al., 2004; Peffers et al., 2007; Gregor & Hevner, 2013; Venable et al., 2016)
- **حالت استقرار:** `Local-Only` (`localhost:8100` بک‌اند FastAPI | `localhost:5178` فرانت‌اند React/Vite) — آماده کانتینری‌سازی با `Docker Compose`

---

## ۱. ساختار مخزن و نگاشت ردیابی (`Q01–Q04` · `R01–R08` · `D01–D07` · `F01–F07` · `T01–T06`)

```text
DBA/
├── docs/
│   ├── 00_references/          # قالب‌های رسمی استاد، اسلاید کارگاه، بازخورد و قفل دامنه
│   ├── 01_proposal/            # پروپوزال رسمی DSR (.docx / .pdf)، ماتریس پیشینه ۱۳ مقاله و شکل‌های ۱ و ۲
│   ├── 02_requirements_data/   # راهنمای مصاحبه، نیازمندی‌های R01-R08، فرهنگ داده، سیاست ضدنشت و گزارش کیفیت
│   ├── 03_evaluation/          # dev_set (۲۰)، locked_test_set (۶۰ + SHA-256)، نتایج، تحلیل خطا، پروتکل T06 و شکل‌های ۳ و ۴
│   └── 04_thesis_defense/      # پایان‌نامه ۶ فصلی (.docx / .pdf)، اسکرین‌شات MVP، اسلاید دفاع، راهنمای ۲۵ سؤال و چک‌لیست
├── logs/
│   ├── design_decision_log.md  # دفتر تصمیم طراحی (D01–D07)
│   ├── change_log.md           # ثبت تغییرات نسبت به طرح اولیه و پروپوزال (CHG-01–CHG-07)
│   └── experiment_log.md       # گزارش تمام آزمایش‌های EXP-00 تا EXP-05
├── src/
│   ├── data_pipeline/          # نرمال‌ساز فارسی، مخزن PUBLIC_REAL، مولد SYNTHETIC و قطعه‌بندی جدول‌محور (D05)
│   ├── backend/                # FastAPI، Hybrid RAG، موتور محاسباتی قطعی Pandas، RBAC، گاردریل، LLM Router و SQLite
│   ├── frontend/               # رابط وب فارسی RTL (React + TypeScript + Vite + Tailwind CSS)
│   └── eval/                   # آزمون‌های pytest (۱۹ تست)، ارزیابی تکوینی و ارزیابی قفل‌شده + ۴ Ablation
├── scripts/                    # اسکریپت‌های تولید نمودار، اسکرین‌شات زنده، ساخت/راستی‌آزمایی Word و خروجی PDF
├── Dockerfile.backend
├── docker-compose.yml
├── requirements.txt
└── .env.example
```

---

## ۲. اجرای سریع روی سیستم لوکال (Windows / Linux / macOS)

### پیش‌نیازها
- Python `3.11+` (توصیه: `uv` یا `venv`)
- Node.js `20+` و `npm`

### گام ۱ — راه‌اندازی محیط پایتون و بک‌اند (پورت `8100`)
```powershell
uv venv .venv
uv pip install --python .\.venv\Scripts\python.exe -r requirements.txt
.\.venv\Scripts\python.exe -m uvicorn src.backend.main:app --host 127.0.0.1 --port 8100 --reload
```

### گام ۲ — راه‌اندازی رابط کاربری فارسی RTL (پورت `5178`)
```powershell
cd src\frontend
npm install
npm run dev
```
سپس آدرس `http://127.0.0.1:5178` را در مرورگر باز کنید.

### اجرای اختیاری با Docker Compose
```powershell
docker compose up -d --build
```
*(برای سرورهای داخل ایران می‌توان `BASE_PYTHON=docker.arvancloud.ir/python:3.11-slim`، `PIP_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple` و `NPM_REGISTRY=https://registry.npmmirror.com` را در فایل `.env` تنظیم کرد.)*

---

## ۳. بازتولید کامل آزمایش‌ها و ارزیابی مستقل (`EXP-00` تا `EXP-04`)

```powershell
# ۱. بازسازی مخزن داده پاکسازی‌شده و گزارش کیفیت داده (D05, R05):
.\.venv\Scripts\python.exe -m src.data_pipeline.build_corpus

# ۲. اجرای ۱۹ تست واحد، امنیتی RBAC و یکپارچگی API (T01 / EXP-00):
.\.venv\Scripts\python.exe -m pytest -v src/eval/tests/

# ۳. ارزیابی تکوینی روی مجموعه توسعه ۲۰ سؤالی (EXP-02: v0.9-dev -> v1.0-frozen):
.\.venv\Scripts\python.exe -m src.eval.run_formative_dev

# ۴. ارزیابی قفل‌شده تک‌باره روی ۶۰ پرسش (بررسی خودکار SHA-256 + B1 + MVP + ۴ Ablation):
.\.venv\Scripts\python.exe -m src.eval.run_locked_eval

# ۵. (اختیاری) افزودن مقایسه مدل اقتصادی در برابر پیشرفته پس از تنظیم کلید در .env:
.\.venv\Scripts\python.exe -m src.eval.run_locked_eval --with-llm

# ۶. تولید نمودارهای فارسی ۳۰۰ DPI:
.\.venv\Scripts\python.exe scripts/generate_eval_figures.py
```

---

## ۴. خلاصه نتایج تأییدشده روی مجموعه آزمون قفل‌شده ۶۰ سؤالی

- **قفل ضدنشت (`locked_test_set.json` SHA-256):** `af48b530b36cde6aa646a7bc48a317c13f72f910a1bb3e6faa4798f490a62bb5`
- **آزمون نرم‌افزاری (`T01`):** `19/19` قبول (`100%`)
- **`MVP v1.0-frozen` در برابر `B1 (BM25-only)`:**
  - `Recall@5`: **`1.0000`** (در برابر `0.5778`) | `MRR`: **`0.9889`** (در برابر `0.5222`)
  - وفاداری استناد: **`97.28%`** | صحت عددی: **`100.0%`** (در برابر `0.0%`)
  - صحت امتناع: **`100.0%`** (در برابر `0.0%`) | نشت RBAC: **`0.0%`** (در برابر `100.0%`)
  - **نرخ خطای بحرانی:** **`0.0%`** (در برابر **`56.67%`** در `B1`، `33.33%` با حذف موتور پایتون، `13.33%` با حذف گاردریل)
  - کیفیت نگارش فارسی: **`5.0 / 5`** | تأخیر `p50 / p95`: **`20.46 / 78.12 ms`**

---

## ۵. شفافیت اخلاقی: داده ساختگی و استفاده از ابزارهای هوش مصنوعی
- **تفکیک منشأ داده:** هیچ داده محرمانه یا هویتی (PII) از شرکت آی‌بی‌شاپ خارج نشده است. اسناد عمومی با برچسب `PUBLIC_REAL` و جداول بنچمارک رقبا و یادداشت‌های آزمون RBAC با برچسب صریح `SYNTHETIC` تفکیک شده‌اند و نتایج داده‌های ساختگی به سود یا ریسک واقعی آی‌بی‌شاپ تعمیم داده نمی‌شود.
- **اعلام شفاف استفاده از ابزارهای AI:** در توسعه کد، ویرایش ساختاری متن و طراحی تست‌ها از دستیارهای هوش مصنوعی تحت نظارت کامل، طراحی معماری و بازبینی چشمی پژوهشگر استفاده شده و تمام شواهد، منابع علمی (۱۳ مقاله راستی‌آزمایی‌شده) و ارزیابی‌ها به‌صورت مستقل و قابل بازتولید تأیید گردیده‌اند.

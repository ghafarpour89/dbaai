# PROJECT_BLUEPRINT.md — معماری و نقشه جامع پروژه DBA هوش مصنوعی

## ۱. خلاصه پروژه
- **عنوان فارسی:** طراحی، پیاده‌سازی و ارزیابی دستیار مستند و تحلیلی پایش صندوق‌های سرمایه‌گذاری و تحلیل رقبا برای مدیران محصول (مطالعه موردی: شرکت آی‌بی‌شاپ)
- **عنوان انگلیسی:** Design, Implementation, and Evaluation of a Grounded Analytical Assistant for Investment Fund Monitoring and Competitor Benchmarking for Product Managers (Case Study: iBshop)
- **روش پژوهش:** پژوهش علم طراحی (DSR — Hevner et al., 2004; Peffers et al., 2007; Gregor & Hevner, 2013; Venable et al., 2016)
- **سطح تحویل:** MVP اجرایی و قابل بازتولید (`v1.0-frozen`) + پروپوزال رسمی (۱۸ صفحه) + پایان‌نامه ۶ فصلی (۳۶ صفحه) + بسته دفاع (۱۸ اسلاید + ۲۵ سؤال)

## ۲. ساختار پوشه‌ها
```text
DBA/
├── data/
│   ├── raw/                    # اسناد خام پیش از پاکسازی
│   ├── processed/              # اسناد پاکسازی‌شده (19 سند / 38 قطعه) و جدول بنچمارک ساختگی (15 صندوق)
│   └── runtime/                # پایگاه داده SQLite ممیزی و ارزیابی کاربری (نادیده‌گرفته‌شده در Git)
├── docs/
│   ├── 00_references/          # قالب‌های رسمی استاد، اسلاید کارگاه، بازخورد و قفل دامنه
│   ├── 01_proposal/            # پیشینه ۱۳ مقاله، نمودارها (fig1/fig2)، پروپوزال Word/PDF و ایمیل استاد
│   ├── 02_requirements_data/   # راهنمای مصاحبه، نیازمندی‌های R01-R08، فرهنگ داده، ضدنشت و گزارش کیفیت
│   ├── 03_evaluation/          # dev_set (۲۰)، locked_test_set (۶۰ + SHA-256)، نتایج، تحلیل خطا، پروتکل T06 و fig3/fig4
│   └── 04_thesis_defense/      # پایان‌نامه ۶ فصلی Word/PDF، اسکرین‌شات زنده fig5، اسلاید دفاع، راهنمای ۲۵ سؤال و چک‌لیست
├── logs/
│   ├── design_decision_log.md  # دفتر تصمیم طراحی (D01–D07)
│   ├── change_log.md           # ثبت تغییرات نسبت به طرح اولیه و پروپوزال (CHG-01–CHG-07)
│   └── experiment_log.md       # گزارش تمام آزمایش‌های EXP-00 تا EXP-05
├── src/
│   ├── backend/                # FastAPI (8100)، Hybrid RAG، موتور Pandas بدون exec، RBAC، گاردریل، LLM Router و SQLite
│   ├── frontend/               # رابط کاربری فارسی RTL (React + TypeScript + Vite + Tailwind روی پورت 5178)
│   ├── data_pipeline/          # نرمال‌ساز فارسی، مخزن PUBLIC_REAL، مولد SYNTHETIC و قطعه‌بندی جدول‌محور
│   └── eval/                   # ۱۹ آزمون pytest، ارزیابی تکوینی، ارزیابی قفل‌شده ۶۰ سؤالی و ۴ Ablation
├── scripts/                    # اسکریپت‌های نمودار، اسکرین‌شات زنده، تزریق Word، راستی‌آزمایی و اسلاید دفاع
├── Dockerfile.backend
├── docker-compose.yml
├── requirements.txt
├── .env.example
├── AGENTS.md
├── PROJECT_BLUEPRINT.md
├── HANDOFF.md
└── README.md
```

## ۳. پشته فنی (Tech Stack — حالت `Local-Only`)
- **Backend (`localhost:8100`):** Python 3.11+، FastAPI، Pydantic v2، جست‌وجوی ترکیبی فارسی (`BM25 + Dense Char-Ngram/Word SVD + RRF`)، موتور محاسباتی قطعی پایتون (`Pandas/NumPy` با توابع امن و بدون `exec`/`eval`)، کنترل دسترسی پیش از بازیابی (`Pre-Retrieval RBAC`)، گاردریل عدم کفایت شواهد، `Audit Log` در SQLite، و `Multi-Provider LLM Router` (سازگار با OpenAI/OpenRouter/رپرهای ایرانی، Gemini و حالت قطعی `extractive_offline`).
- **Frontend (`localhost:5178`):** React 18 + TypeScript + Vite + Tailwind CSS با طراحی کاملاً فارسی RTL (UI-First)، نمایش کارت استناد، پنل بازبینی انسانی (`HITL`)، سوییچ نقش RBAC، داشبورد مقایسه خط مبنا و تب ارزیابی کاربری ۵ دقیقه‌ای (`T06`).
- **Deployment:** `Local-Only` با `Docker Compose` آماده اجرا (پشتیبانی از میرورهای داخلی ایران) و متصل به مخزن عمومی گیت‌هاب شخصی (`https://github.com/ghafarpour89/dbaai.git`) — مطلقاً بدون اتصال به سرور شرکتی.

## ۴. وضعیت مایلستون‌های اجرایی (۱۰۰٪ تکمیل‌شده + ارتقای پروپوزال `v2`)
- ✅ **مایلستون ۱ (فاز ۰ تا ۲):** قفل دامنه، پیشینه علمی ۱۳ مقاله راستی‌آزمایی‌شده، بازطراحی کامل پروپوزال رسمی `Proposal_Alireza_Ghaffarpour_DSR_v2.docx/.pdf` (**۱۵ صفحه A4**، ۱۳ جدول Booktabs، جلد اختصاصی، مراجع APA، ۰ خطا؛ `v1` به‌عنوان نسخه پایه حفظ شد) و ایمیل آماده ارسال به استاد راهنما.
- ✅ **مایلستون ۲ (فاز ۳):** ابزار نیازسنجی، خط لوله داده فارسی (`۱۹ سند` / `۳۸ قطعه` / `۱۵ صندوق ساختگی`)، گزارش کیفیت داده و قفل‌سازی مجموعه آزمون ۶۰ سؤالی (`SHA-256`).
- ✅ **مایلستون ۳ (فاز ۴ و ۵):** پیاده‌سازی کامل MVP (بک‌اند + فرانت‌اند)، قبولی `۱۹/۱۹` تست `pytest`، ارزیابی تکوینی (`v0.9-dev → v1.0-frozen`)، ارزیابی قفل‌شده ۶۰ سؤالی در برابر `B1` (`Critical Error: 0% vs 56.67%`)، ۴ آزمون Ablation، تحلیل خطا و نمودارهای ۳۰۰ DPI.
- ✅ **مایلستون ۴ (فاز ۶ و ۷):** `Docker Compose` و `README.md` قابل بازتولید، پایان‌نامه ۶ فصلی رسمی `.docx/.pdf` (**۳۶ صفحه**، ۱۷ جدول، ۵ شکل، ۰ خطا)، اسلاید ۱۸گانه دفاع (`.html/.pdf`) و راهنمای ۲۵ سؤال دفاع.

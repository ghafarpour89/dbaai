# فرهنگ داده و شمای مخازن اطلاعاتی (`Data Dictionary`)

- **شناسه سند:** `DATA-DICT-01`
- **مرتبط با:** `R05`، `R06`، `R08`، `D02`، `D05`، `D06`

---

## ۱. تفکیک منشأ و سطح دسترسی داده‌ها
تمام رکوردهای سامانه دارای دو برچسب اجباری هستند:
- **`source_type`:**
  - `PUBLIC_REAL`: برگرفته از اطلاعات عمومی و رسمی منتشرشده درباره صندوق‌ها و خدمات آی‌بی‌شاپ (فاقد هرگونه داده محرمانه یا PII).
  - `SYNTHETIC`: داده‌های ساختگی و کنترل‌شده برای آزمون موتور محاسباتی بنچمارک رقبا و آزمون امنیت کنترل دسترسی (`RBAC`). **نتایج روی این داده‌ها به هیچ عنوان به سود یا ریسک واقعی آی‌بی‌شاپ تعمیم داده نمی‌شود.**
- **`access_level`:**
  - `public`: قابل دسترس برای همه نقش‌ها (`public`, `product_team`, `executive_only`).
  - `product_team`: قابل دسترس برای `product_team` و `executive_only`.
  - `executive_only`: صرفاً قابل دسترس برای `executive_only`.

---

## ۲. شمای مخزن اسناد و قطعات (`data/processed/chunks.json`)

| نام فیلد | نوع | اجباری | توضیح و مقادیر مجاز |
| :--- | :--- | :---: | :--- |
| `chunk_id` | `string` | بله | شناسه یکتای قطعه (مانند `IB-GANJ-01-C01`) |
| `doc_id` | `string` | بله | شناسه سند مرجع (مانند `IB-GANJ-01` یا `SYN-NOTE-05`) |
| `title` | `string` | بله | عنوان رسمی فارسی سند |
| `version` | `string` | بله | شماره نسخه سند (مانند `1405-Q3`) |
| `effective_date` | `string` | بله | تاریخ اعتبار سند به شمسی (`1405/09/15`) |
| `section` | `string` | بله | عنوان بخش/زیربخش سند که قطعه از آن استخراج شده است |
| `chunk_type` | `enum` | بله | `prose` (متن تشریحی) یا `table` (جدول کامل بدون شکست ردیف) |
| `source_type` | `enum` | بله | `PUBLIC_REAL` یا `SYNTHETIC` |
| `access_level` | `enum` | بله | `public` \| `product_team` \| `executive_only` |
| `text` | `string` | بله | متن پاکسازی‌شده فارسی برای نمایش به کاربر و نقل‌قول شاهد |
| `text_normalized` | `string` | بله | متن نرمال‌سازی‌شده (یکسان‌سازی ی/ک، ارقام و نیم‌فاصله) برای نمایه‌سازی BM25/Dense |

---

## ۳. شمای جدول ساختاریافته بنچمارک صندوق‌ها و رقبا (`SYN-BENCH-01`)
مسیر فایل‌ها: `data/processed/benchmark_funds.json` و `data/processed/benchmark_funds.csv`  
سطح دسترسی: `product_team` | برچسب منشأ: `SYNTHETIC` | تعداد رکورد: ۱۵ صندوق (۵ صندوق آی‌بی‌شاپ با ارقام ساختگی مقایسه‌ای + ۱۰ صندوق از ۴ رقیب فرضی: الف، ب، ج، د)

| نام ستون | نوع | واحد / دامنه | توضیح |
| :--- | :--- | :--- | :--- |
| `fund_id` | `string` | `SYN-IB-01..05` / `SYN-COMP-01..10` | شناسه یکتای صندوق در جدول بنچمارک |
| `fund_name` | `string` | فارسی | نام صندوق |
| `platform` | `string` | `آی‌بی‌شاپ` یا `رقیب فرضی الف..د` | پلتفرم عرضه‌کننده |
| `is_ibshop` | `bool` | `true` / `false` | نشانگر تعلق به آی‌بی‌شاپ |
| `fund_type` | `enum` | `درآمد ثابت` \| `مختلط` \| `سهامی` \| `طلا` | نوع صندوق |
| `trading_type` | `enum` | `صدور و ابطالی` \| `ETF` | ساختار معاملاتی صندوق |
| `risk_level` | `enum` | `کم` \| `میانه` \| `زیاد` | سطح ریسک صندوق |
| `annual_yield_pct` | `float` | درصد سالانه (`%`) | نرخ بازدهی اسمی سالانه (مقدار ساختگی برای آزمون محاسباتی) |
| `effective_yield_pct` | `float` | درصد سالانه (`%`) | نرخ بازدهی مؤثر سالانه با فرض سود مرکب (مقدار ساختگی) |
| `aum_hemmat` | `float` | همت (هزار میلیارد تومان) | دارایی تحت مدیریت ساختگی برای آزمون تجمیع و رتبه‌بندی |
| `redemption_days` | `int` | روز کاری (`1`, `2`, `3`) | مدت زمان تسویه ابطال |
| `instant_redemption` | `bool` | `true` / `false` | پشتیبانی از ابطال فوری / ۲۴ ساعته |
| `issuance_fee_pct` | `float` | درصد (`%`) | کارمزد صدور/خرید |
| `early_redemption_fee_pct` | `float` | درصد (`%`) | کارمزد ابطال زودهنگام |
| `management_fee_pct` | `float` | درصد سالانه (`%`) | کارمزد مدیریت سالانه |
| `min_invest_irr` | `int` | ریال | حداقل مبلغ سرمایه‌گذاری |
| `collateral_credit` | `bool` | `true` / `false` | امکان دریافت اعتبار با توثیق واحدهای صندوق |
| `reinvest_from_profit` | `bool` | `true` / `false` | قابلیت صدور مجدد از محل سود |
| `has_liquidity_guarantor` | `bool` | `true` / `false` | وجود ضامن نقدشوندگی رسمی |
| `source_type` | `string` | ثابت `"SYNTHETIC"` | برچسب شفاف منشأ داده |
| `access_level` | `string` | ثابت `"product_team"` | سطح دسترسی جدول در لایه RBAC |

---

## ۴. شمای پایگاه داده ممیزی و ارزیابی کاربری (`data/runtime/dba_audit.sqlite3`)

### جدول `audit_logs`
ثبت ۱۰۰٪ تعاملات سامانه و بازخوردهای انسانی (`R08`):
- `id` (INTEGER PK), `query_id` (TEXT UNIQUE), `created_at` (TEXT ISO-8601), `user_role` (TEXT), `query_text` (TEXT), `route` (TEXT), `status` (TEXT: `answered` | `abstained` | `rbac_denied`), `provider` (TEXT), `model_name` (TEXT), `latency_ms` (REAL), `prompt_tokens` (INTEGER), `completion_tokens` (INTEGER), `estimated_cost_usd` (REAL), `source_types_json` (TEXT), `citations_count` (INTEGER), `persian_quality_score` (REAL), `hitl_status` (TEXT: `pending` | `approved` | `rejected`), `hitl_error_category` (TEXT), `hitl_comment` (TEXT).

### جدول `user_eval_sessions`
ثبت نشست‌های ارزیابی کاربری واقعی (`T06` — پروتکل ۵ دقیقه‌ای با توازن ترتیب):
- `id` (INTEGER PK), `created_at` (TEXT), `evaluator_code` (TEXT), `evaluator_role` (TEXT), `order_group` (TEXT: `A_manual_first` | `B_mvp_first`), `tasks_json` (TEXT), `likert_trust` (INTEGER 1–5), `likert_citation` (INTEGER 1–5), `likert_speed` (INTEGER 1–5), `likert_persian` (INTEGER 1–5), `likert_overall` (INTEGER 1–5), `qualitative_comment` (TEXT).

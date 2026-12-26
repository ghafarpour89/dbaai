"""Generate the 18-Slide Interactive Persian RTL Defense Deck (HTML + 16:9 Landscape PDF)
structured around Dr. Mousavian's 4 Core Defense Questions, plus preview PNGs for visual check.

Usage:
    .\.venv\Scripts\python.exe scripts/build_defense_deck.py
"""
from __future__ import annotations

import base64
import os
import subprocess
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "04_thesis_defense"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_HTML = OUT_DIR / "defense_deck.html"
OUT_PDF = OUT_DIR / "Defense_Alireza_Ghaffarpour_DSR_v1.pdf"

FIG1 = ROOT / "docs" / "01_proposal" / "figures" / "fig1_dsrm_process.png"
FIG2 = ROOT / "docs" / "01_proposal" / "figures" / "fig2_architecture.png"
FIG3 = ROOT / "docs" / "03_evaluation" / "figures" / "fig3_baseline_ablation.png"
FIG4 = ROOT / "docs" / "03_evaluation" / "figures" / "fig4_category_latency.png"
FIG5 = ROOT / "docs" / "04_thesis_defense" / "figures" / "fig5_mvp_ui_screenshot.png"

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
EDGE = next((p for p in EDGE_CANDIDATES if os.path.exists(p)), None)
if not EDGE:
    raise RuntimeError("Microsoft Edge not found.")


def img_data_uri(path: Path) -> str:
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def build_html() -> str:
    u1, u2, u3, u4, u5 = (img_data_uri(p) for p in (FIG1, FIG2, FIG3, FIG4, FIG5))

    slides = [
        # Slide 1: Cover
        f"""
        <section class="slide cover">
          <div class="badge-top">دانشکدگان مدیریت دانشگاه تهران · دوره عالی DBA هوش مصنوعی در کسب‌وکار</div>
          <h1>طراحی، پیاده‌سازی و ارزیابی دستیار مستند و تحلیلی<br/>پایش صندوق‌های سرمایه‌گذاری و تحلیل رقبا برای مدیران محصول</h1>
          <p class="subtitle">مطالعه موردی: شرکت آی‌بی‌شاپ (iBshop) · روش پژوهش علم طراحی (DSR)</p>
          <div class="meta-grid">
            <div><span>پژوهشگر:</span><strong>علیرضا غفارپور</strong></div>
            <div><span>استاد راهنما:</span><strong>دکتر علی موسویان</strong></div>
            <div><span>استاد مشاور:</span><strong>دکتر ایوب محمدیان</strong></div>
            <div><span>تاریخ دفاع:</span><strong>زمستان ۱۴۰۵</strong></div>
          </div>
        </section>
        """,
        # Slide 2: Agenda mapped to 4 Defense Questions
        """
        <section class="slide">
          <div class="s-head"><span class="num">۰۲</span><h2>نقشه ارائه: پاسخ مستند به ۴ پرسش کلیدی جلسه دفاع</h2></div>
          <div class="grid-2">
            <div class="card accent-blue"><h3>۱. چه مسئله دقیقی و برای چه کسی حل شد؟</h3><p>گلوگاه پایش صندوق‌ها و تحلیل رقبا در واحد مدیریت محصول آی‌بی‌شاپ (۶–۱۰ نفر از ۱۰۰ پرسنل؛ ۱۵۰ همت AUM) و چرایی ضرورت ترکیب AI + کد قطعی.</p></div>
            <div class="card accent-indigo"><h3>۲. چرا این طراحی به‌جای گزینه‌های دیگر انتخاب شد؟</h3><p>چرخه ۶مرحله‌ای DSRM، معماری ۵لایه (Hybrid RAG + Pandas بدون exec + Pre-Retrieval RBAC + گاردریل) و ۷ تصمیم طراحی (D01–D07).</p></div>
            <div class="card accent-green"><h3>۳. مصنوع در برابر خط مبنا چگونه عمل کرد؟</h3><p>قبولی ۱۰۰٪ تست‌های pytest (۱۹/۱۹)، ارزیابی تک‌باره روی ۶۰ سؤال قفل‌شده (SHA-256)، کاهش خطای بحرانی از ۵۶.۶۷٪ به ۰٪ و تحلیل خطا.</p></div>
            <div class="card accent-amber"><h3>۴. چه دانش طراحی و محدودیت‌هایی آموخته شد؟</h3><p>۵ اصل طراحی تجویزی (DP01–DP05) مستخرج از ۴ آزمون Ablation، محدودیت‌های صادقانه داده ساختگی و نقشه راه آینده.</p></div>
          </div>
        </section>
        """,
        # Slide 3: Q1 - Context & Problem
        """
        <section class="slide">
          <div class="s-head"><span class="num">۰۳</span><h2>سؤال ۱ — زمینه سازمانی و بیان مسئله مستند (آی‌بی‌شاپ)</h2></div>
          <div class="kpi-row">
            <div class="kpi"><strong>~۱۰۰ نفر</strong><span>کل پرسنل آی‌بی‌شاپ</span></div>
            <div class="kpi"><strong>~۱۵۰ همت</strong><span>دارایی تحت مدیریت (AUM پویا)</span></div>
            <div class="kpi"><strong>۶ تا ۱۰ نفر</strong><span>واحد مدیریت محصول (۶٪–۱۰٪)</span></div>
            <div class="kpi"><strong>&gt; ۶۰٪</strong><span>پوشش تصمیم‌گیری سبد صندوق‌ها</span></div>
          </div>
          <div class="card mt-16">
            <h3>مسئله اصلی واحد مدیریت محصول</h3>
            <ul>
              <li>پراکندگی دانش مقرراتی فارسی (امیدنامه‌ها، شرایط صدور/ابطال، ضامن نقدشوندگی، توثیق، سجام) در کنار جداول اکسل بنچمارک رقبا.</li>
              <li><strong>پیامد ۱:</strong> کندی تحلیل‌های پیش از تصمیم و واکنش دیرهنگام به تغییرات نرخ و ویژگی‌های رقبا.</li>
              <li><strong>پیامد ۲:</strong> خطر <strong>خطای بحرانی</strong> در استخراج بندهای استثنا یا محاسبات مقایسه‌ای دستی.</li>
              <li><strong>پیامد ۳:</strong> وابستگی به حافظه فردی و نبود ردپای استنادی قابل ممیزی (Audit Trail).</li>
            </ul>
          </div>
        </section>
        """,
        # Slide 4: Q1 - Why AI + Deterministic Code
        """
        <section class="slide">
          <div class="s-head"><span class="num">۰۴</span><h2>سؤال ۱ — چرا اکسل، Ctrl+F یا LLM خام کافی نیستند؟</h2></div>
          <table class="tbl">
            <thead><tr><th>رویکرد</th><th>نقطه قوت</th><th>محدودیت ساختاری در واحد محصول آی‌بی‌شاپ</th></tr></thead>
            <tbody>
              <tr><td><strong>جست‌وجوی دستی / Ctrl+F</strong></td><td>کنترل مستقیم تحلیل‌گر</td><td>ناتوانی در درک مترادف‌های فارسی («وثیقه/توثیق»، «سود مرکب/صدور از محل سود») و ترکیب چندسندی</td></tr>
              <tr><td><strong>داشبورد BI / اکسل ایستا</strong></td><td>محاسبات دقیق روی جدول</td><td>عدم پوشش متون غیرساختاریافته امیدنامه و نبود انعطاف برای پرسش‌های متنوع زبان طبیعی</td></tr>
              <tr><td><strong>LLM خام (Zero-shot)</strong></td><td>پاسخ سریع به زبان طبیعی</td><td>عدم دسترسی به اسناد به‌روز، توهم عددی (FinQA, 2021) و افشای غیرمجاز بدون RBAC</td></tr>
              <tr class="hi"><td><strong>معماری منتخب (Hybrid RAG + Pandas)</strong></td><td><strong>تناسب کامل با مسئله</strong></td><td><strong>بازیابی مستند فارسی + محاسبه ۱۰۰٪ قطعی پایتون + گاردریل امتناع + Pre-Retrieval RBAC</strong></td></tr>
            </tbody>
          </table>
        </section>
        """,
        # Slide 5: Literature & Gaps
        """
        <section class="slide">
          <div class="s-head"><span class="num">۰۵</span><h2>مرور پیشینه (۱۳ مقاله راستی‌آزمایی‌شده) و دو شکاف پژوهش</h2></div>
          <div class="grid-2">
            <div class="card">
              <h3>ستون‌های علمی پیشینه</h3>
              <ul>
                <li><strong>روش DSR/FEDS:</strong> Hevner (2004)، Peffers (2007)، Gregor &amp; Hevner (2013)، Venable (2016).</li>
                <li><strong>بازیابی ترکیبی:</strong> Cormack (2009 — RRF)، Lewis (2020 — RAG)، Gao (2023)، Sawarkar (2024).</li>
                <li><strong>استدلال مالی:</strong> Chen (2021 — FinQA) و Reddy (2024 — DocFinQA): شکست LLM بدون کد قطعی و قطعه‌بندی جدول‌محور.</li>
                <li><strong>وفاداری استناد:</strong> Wallat et al. (2025): تا ۵۷٪ استنادهای RAG ساده توجیه‌سازی پسینی است.</li>
              </ul>
            </div>
            <div class="card accent-indigo">
              <h3>تفکیک دو شکاف پژوهش</h3>
              <p><strong>شکاف کاربردی (Practical Gap):</strong> نبود ابزار یکپارچه فارسی در آی‌بی‌شاپ برای ترکیب امیدنامه + جدول رقبا با استناد قابل ممیزی و RBAC.</p>
              <p class="mt-12"><strong>شکاف دانشی (Design/Knowledge Gap):</strong> کمبود شواهد تجربی قابل بازتولید از سهم هر مؤلفه معماری (Ablation) بر کاهش <em>نرخ خطای بحرانی</em> در اسناد مالی فارسی.</p>
            </div>
          </div>
        </section>
        """,
        # Slide 6: Questions & Requirements
        """
        <section class="slide">
          <div class="s-head"><span class="num">۰۶</span><h2>پرسش‌های پژوهش (Q01–Q04) و نیازمندی‌های ۶گانه (R01–R08)</h2></div>
          <div class="grid-2">
            <div class="card">
              <h3>چهار پرسش پژوهش</h3>
              <ul>
                <li><strong>Q01:</strong> نیازمندی‌ها، گلوگاه‌ها و خطاهای مدیران محصول چیست؟</li>
                <li><strong>Q02:</strong> چه معماری ترکیبی پاسخ مستند و بدون توهم عددی می‌دهد؟</li>
                <li><strong>Q03:</strong> عملکرد MVP در برابر خطوط مبنا و خطای بحرانی چگونه است؟</li>
                <li><strong>Q04:</strong> آزمون حذف مؤلفه چه اصول طراحی برای فین‌تک ایران تولید می‌کند؟</li>
              </ul>
            </div>
            <div class="card">
              <h3>آستانه‌های پذیرش پیش از آزمون (R01–R08)</h3>
              <ul>
                <li><strong>R02 (استناد):</strong> Recall@5 ≥ 0.85، MRR ≥ 0.75، Faithfulness ≥ 90%</li>
                <li><strong>R03 (محاسبه):</strong> Numerical Accuracy = 100% (کد قطعی بدون exec)</li>
                <li><strong>R04 (کیفیت):</strong> Critical Error ≤ 2%، فارسی ≥ ۴/۵، p95 ≤ 3s</li>
                <li><strong>R06/R07 (امنیت):</strong> RBAC Leak = 0%، Abstention ≥ 90%</li>
                <li><strong>R08 (انسان):</strong> ثبت ۱۰۰٪ در SQLite Audit Log + هشدار SYNTHETIC</li>
              </ul>
            </div>
          </div>
        </section>
        """,
        # Slide 7: Q2 - DSRM Figure 1
        f"""
        <section class="slide">
          <div class="s-head"><span class="num">۰۷</span><h2>سؤال ۲ — چرخه شش‌مرحله‌ای DSRM و راهبرد FEDS (شکل ۱)</h2></div>
          <div class="img-box"><img src="{u1}" alt="DSRM" /></div>
        </section>
        """,
        # Slide 8: Q2 - Architecture Figure 2
        f"""
        <section class="slide">
          <div class="s-head"><span class="num">۰۸</span><h2>سؤال ۲ — معماری ۵لایه نهایی و تصمیم‌های طراحی D01–D07 (شکل ۲)</h2></div>
          <div class="img-box"><img src="{u2}" alt="Architecture" /></div>
        </section>
        """,
        # Slide 9: Data Pipeline & Anti-Leakage
        """
        <section class="slide">
          <div class="s-head"><span class="num">۰۹</span><h2>خط لوله داده فارسی (D05) و سیاست ضدنشت (Anti-Leakage)</h2></div>
          <div class="kpi-row">
            <div class="kpi"><strong>۱۹ سند</strong><span>۱۰ PUBLIC_REAL + ۹ SYNTHETIC</span></div>
            <div class="kpi"><strong>۳۸ قطعه</strong><span>۴/۴ جدول سالم · ۰ فراداده ناقص</span></div>
            <div class="kpi"><strong>۲۷۲ اصلاح</strong><span>۷۵ عربی · ۷۱ رقم · ۱۱۵ نیم‌فاصله</span></div>
            <div class="kpi"><strong>۲۰ + ۶۰ سؤال</strong><span>جداسازی کامل dev و locked (SHA-256)</span></div>
          </div>
          <div class="card mt-16 accent-amber">
            <h3>شفافیت داده ساختگی و قفل آزمون</h3>
            <ul>
              <li><strong>جدول بنچمارک (SYN-BENCH-01):</strong> ۱۵ صندوق × ۲۱ ستون (۵ صندوق آی‌بی‌شاپ + ۴ رقیب فرضی الف تا د) با برچسب دائمی <code>SYNTHETIC</code> — عدم تعمیم به سود یا ریسک واقعی.</li>
              <li><strong>قفل رمزی SHA-256:</strong> فایل <code>locked_test_set.json</code> (۲۵ عادی، ۲۰ عددی، ۱۰ خارج از دامنه، ۵ RBAC) پیش از ارزیابی قفل شد (<code>af48b530...a62bb5</code>).</li>
            </ul>
          </div>
        </section>
        """,
        # Slide 10: Live MVP Screenshot (Figure 5)
        f"""
        <section class="slide">
          <div class="s-head"><span class="num">۱۰</span><h2>نمایش کاربرد عملی — اجرای زنده رابط وب فارسی RTL (شکل ۵)</h2></div>
          <div class="img-box tall"><img src="{u5}" alt="Live MVP UI" /></div>
        </section>
        """,
        # Slide 11: Q3 - Baseline & Ablation Comparison (Figure 3)
        f"""
        <section class="slide">
          <div class="s-head"><span class="num">۱۱</span><h2>سؤال ۳ — نتایج قفل‌شده ۶۰ سؤالی: MVP در برابر B1 و Ablation (شکل ۳)</h2></div>
          <div class="img-box"><img src="{u3}" alt="Baseline and Ablation" /></div>
        </section>
        """,
        # Slide 12: Q3 - Category Breakdown & Latency (Figure 4)
        f"""
        <section class="slide">
          <div class="s-head"><span class="num">۱۲</span><h2>سؤال ۳ — عملکرد ۴ دسته سؤال، کیفیت فارسی و تأخیر p50/p95 (شکل ۴)</h2></div>
          <div class="img-box"><img src="{u4}" alt="Category and Latency" /></div>
        </section>
        """,
        # Slide 13: Error Analysis
        """
        <section class="slide">
          <div class="s-head"><span class="num">۱۳</span><h2>تحلیل عمیق خطا و کنترل خطای بحرانی (۰٪ در برابر ۵۶.۶۷٪)</h2></div>
          <table class="tbl">
            <thead><tr><th>نسخه / خط مبنا</th><th>موارد شکست</th><th>خطای بحرانی</th><th>تحلیل ریشه‌ای و اقدام اصلاحی</th></tr></thead>
            <tbody>
              <tr class="hi"><td><strong>MVP v1.0-frozen</strong></td><td>۱ مورد از ۶۰ (<code>Q-L07</code>)</td><td><strong>۰.۰٪ (۰ مورد)</strong></td><td>سند <code>IB-ANDU-01</code> در رتبه ۱ بازیابی شد؛ صرفاً ۱ کلیدواژه فرعی در خلاصه آفلاین نیامد (غیربحرانی)</td></tr>
              <tr><td><strong>v0.9-dev (تکوینی)</strong></td><td>تداخل RBAC روی <code>dev_set</code></td><td>برطرف‌شده پیش از قفل</td><td>تفکیک دوگامه RBAC (لایه ۱ و ۴ — <code>CHG-06</code>) ← قبولی ۱۹/۱۹ تست <code>pytest</code></td></tr>
              <tr><td><strong>خط مبنا B1 (BM25 خام)</strong></td><td>۴۰ مورد از ۶۰</td><td><strong>۵۶.۶۷٪ (۳۴ مورد)</strong></td><td>۲۰ خطای عددی، ۱۰ شکست امتناع، ۵ نشت RBAC، ۵ نقص واقعیت</td></tr>
              <tr><td><strong>حذف نرمال‌ساز فارسی</strong></td><td>۶ مورد اسنادی از ۲۵</td><td><strong>۱.۶۷٪ (۱ مورد)</strong></td><td>افت موفقیت اسنادی از ۹۶٪ به ۷۶٪ به‌دلیل شکستن جدول و نویز ی/ک فارسی</td></tr>
            </tbody>
          </table>
        </section>
        """,
        # Slide 14: Ablation Study Highlights
        """
        <section class="slide">
          <div class="s-head"><span class="num">۱۴</span><h2>یافته‌های کلیدی آزمون حذف مؤلفه (Ablation Study — EXP-04)</h2></div>
          <div class="grid-2">
            <div class="card accent-red"><h3>۱. حذف موتور پایتون (D02)</h3><p>صحت عددی از <strong>۱۰۰٪ ← ۰٪</strong> سقوط کرد و خطای بحرانی به <strong>۳۳.۳۳٪</strong> جهش یافت. (تأیید FinQA در فین‌تک فارسی)</p></div>
            <div class="card accent-amber"><h3>۲. حذف گاردریل امتناع (D06)</h3><p>صحت امتناع از <strong>۱۰۰٪ ← ۰٪</strong> افت کرد و خطای بحرانی به <strong>۱۳.۳۳٪</strong> رسید (تولید پاسخ برای پیش‌بینی بازار).</p></div>
            <div class="card accent-indigo"><h3>۳. حذف پیش‌پردازش فارسی (D05)</h3><p>نرخ موفقیت اسنادی از <strong>۹۶٪ ← ۷۶٪</strong> و <code>doc_mrr</code> از <strong>0.98 ← 0.9133</strong> افت کرد.</p></div>
            <div class="card accent-green"><h3>۴. یافته صادقانه شاخه برداری (D01)</h3><p>روی مخزن متمرکز ۱۹ سندیِ نرمال‌شده، BM25 به‌تنهایی به <code>MRR=1.0</code> با تأخیر ۲.۳× کمتر (<code>8.7ms</code>) رسید؛ مزیت Hybrid در مقیاس بزرگ است.</p></div>
          </div>
        </section>
        """,
        # Slide 15: User Eval Protocol (T06) & Business Value
        """
        <section class="slide">
          <div class="s-head"><span class="num">۱۵</span><h2>ارزیابی کاربری ۵ دقیقه‌ای (T06) و ارزش کاربردی بالقوه</h2></div>
          <div class="grid-2">
            <div class="card">
              <h3>پروتکل توازن ترتیب (Counterbalancing)</h3>
              <ul>
                <li>پیاده‌سازی‌شده در تب چهارم رابط وب با زمان‌سنج داخلی و ثبت SQLite.</li>
                <li>گروه A (ابتدا دستی B0 ← سپس MVP) و گروه B (برعکس) برای حذف اثر یادگیری.</li>
                <li>فرم لیکرت ۱ تا ۵ در ۵ بُعد (اعتماد، استناد، سرعت، فارسی، رضایت کلی) + خروجی JSON.</li>
                <li><strong>صداقت علمی:</strong> هیچ امتیاز انسانی جعلی ساخته نشده؛ آماده اجرا با ۳–۵ ارزیاب واقعی.</li>
              </ul>
            </div>
            <div class="card accent-blue">
              <h3>تحلیل هزینه و ارزش</h3>
              <ul>
                <li>هزینه اجرای آفلاین و سخت‌افزار اضافی: <strong>صفر</strong> (بدون نیاز به GPU).</li>
                <li>روتر چندارائه‌دهنده (D04) آماده اجرای <code>--with-llm</code> با بودجه ۵–۱۵ دلار برای ۲M توکن.</li>
                <li>زمان آزادشده تحلیل‌گران به‌عنوان <strong>«ارزش بالقوه بهره‌وری»</strong> گزارش می‌شود و نه سود نقدی قطعی.</li>
              </ul>
            </div>
          </div>
        </section>
        """,
        # Slide 16: Q4 - 5 Design Principles
        """
        <section class="slide">
          <div class="s-head"><span class="num">۱۶</span><h2>سؤال ۴ — پنج اصل دانش طراحی تجویزی برای فین‌تک ایران (DP01–DP05)</h2></div>
          <div class="card">
            <ul class="dp-list">
              <li><strong>DP01 (جداسازی محاسبات):</strong> تمام محاسبات عددی مالی را در توابع قطعی پایتون (بدون <code>exec</code>) اجرا کنید؛ حذف آن ۳۳.۳۳٪ خطای بحرانی ایجاد کرد.</li>
              <li><strong>DP02 (امنیت پیشینی دوگامه):</strong> فیلتر RBAC را پیش از بازیابی اعمال کنید و مسدودسازی صریح لایه ۱ را از بررسی فراداده لایه ۴ تفکیک کنید (نشت ۰٪).</li>
              <li><strong>DP03 (مقیاس‌محوری بازیابی فارسی):</strong> ابتدا نرمال‌سازی فارسی و قطعه‌بندی جدول‌محور را کامل کنید؛ در مخازن زیر ۵۰ سند BM25 نرمال‌شده سریع‌تر است و Hybrid RRF در مقیاس بزرگ ضروری می‌شود.</li>
              <li><strong>DP04 (گاردریل دوگانه):</strong> قواعد صریح خروج از دامنه + آستانه شواهد کالیبره‌شده روی <code>dev_set</code> را ترکیب کنید.</li>
              <li><strong>DP05 (شفافیت و HITL):</strong> برچسب دائمی <code>PUBLIC_REAL/SYNTHETIC</code> و ثبت ممیزی تأیید/رد انسانی را در UI اجباری کنید.</li>
            </ul>
          </div>
        </section>
        """,
        # Slide 17: Q4 - Limitations & Future Work
        """
        <section class="slide">
          <div class="s-head"><span class="num">۱۷</span><h2>سؤال ۴ — محدودیت‌های صادقانه و نقشه راه آینده</h2></div>
          <div class="grid-2">
            <div class="card accent-amber">
              <h3>پنج محدودیت شفاف</h3>
              <ul>
                <li>استفاده از داده <code>SYNTHETIC</code> برای جدول رقبا (عدم تعمیم به سود/ریسک واقعی).</li>
                <li>مقیاس کوچک مخزن فعلی (۱۹ سند / ۳۸ قطعه).</li>
                <li>اجرای فعلی در حالت آفلاین استخراجی تا تنظیم کلید API زنده (<code>--with-llm</code>).</li>
                <li>در دست اجرا بودن ارزیابی کاربری میدانی <code>T06</code> با ۳ تا ۵ ارزیاب واقعی.</li>
                <li>نبود اتصال زنده به هسته معاملاتی یا پیش‌بینی علّی بازار.</li>
              </ul>
            </div>
            <div class="card accent-green">
              <h3>مسیر توسعه و پژوهش آینده</h3>
              <ul>
                <li><strong>توسعه محصولی در آی‌بی‌شاپ:</strong> اتصال امن به داده‌های رسمی فیپیران، یکپارچه‌سازی SSO و اتصال مدل اقتصادی API.</li>
                <li><strong>پژوهش آتی:</strong> تعیین نقطه شکست مقیاس (BM25 vs Hybrid در مخازن بزرگ فارسی) و سنجش دقیق مصالحه دقت–هزینه مدل اقتصادی vs پیشرفته.</li>
              </ul>
            </div>
          </div>
        </section>
        """,
        # Slide 18: Final Summary & Q&A
        """
        <section class="slide cover end-slide">
          <div class="badge-top">جمع‌بندی نهایی و بسته قابل بازتولید</div>
          <h1>سپاس از توجه هیئت محترم داوران</h1>
          <p class="subtitle">آماده اجرای دموی زنده ۹۰ ثانیه‌ای و پاسخ به پرسش‌های شما هستم</p>
          <div class="kpi-row dark">
            <div class="kpi"><strong>۱۹ / ۱۹</strong><span>تست خودکار pytest</span></div>
            <div class="kpi"><strong>۰.۰٪</strong><span>خطای بحرانی و نشت RBAC</span></div>
            <div class="kpi"><strong>۱۰۰٪</strong><span>صحت عددی و امتناع</span></div>
            <div class="kpi"><strong>۷۸.۱۲ ms</strong><span>تأخیر p95 حالت آفلاین</span></div>
          </div>
          <div class="footer-note">بسته کامل قابل بازتولید: Git + Docker Compose + README.md + Locked SHA-256 Benchmark + Thesis (.docx/.pdf)</div>
        </section>
        """,
    ]

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8" />
<title>ارائه دفاع پایان‌نامه DBA هوش مصنوعی — علیرضا غفارپور (آی‌بی‌شاپ)</title>
<style>
  @page {{ size: 1280px 720px; margin: 0; }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; -webkit-print-color-adjust: exact !important; print-color-adjust: exact !important; }}
  body {{ background: #0f172a; font-family: "B Mitra", "Tahoma", "Segoe UI", sans-serif; color: #0f172a; }}
  .deck {{ display: flex; flex-direction: column; align-items: center; gap: 20px; padding: 20px 0; }}
  .slide {{
    width: 1280px; height: 720px; background: #ffffff;
    padding: 36px 46px; display: flex; flex-direction: column; justify-content: flex-start;
    position: relative; overflow: hidden; box-shadow: 0 12px 32px rgba(0,0,0,0.35);
    page-break-after: always; break-after: page;
  }}
  .slide.cover {{
    background: linear-gradient(135deg, #0f172a 0%, #1e3a5f 60%, #1d4ed8 100%);
    color: #fff; justify-content: center; align-items: center; text-align: center;
  }}
  .badge-top {{
    background: rgba(255,255,255,0.14); border: 1px solid rgba(255,255,255,0.28);
    padding: 8px 22px; border-radius: 999px; font-size: 16px; font-weight: 700; margin-bottom: 24px;
  }}
  .cover h1 {{ font-size: 38px; line-height: 1.45; font-weight: 800; margin-bottom: 16px; }}
  .cover .subtitle {{ font-size: 20px; color: #cbd5e1; margin-bottom: 36px; }}
  .meta-grid {{
    display: grid; grid-template-columns: repeat(4, 1fr); gap: 18px; width: 100%; max-width: 1020px;
    background: rgba(15,23,42,0.45); border: 1px solid rgba(255,255,255,0.2); border-radius: 16px; padding: 18px 22px;
  }}
  .meta-grid span {{ display: block; font-size: 14px; color: #94a3b8; margin-bottom: 4px; }}
  .meta-grid strong {{ font-size: 18px; color: #fff; }}
  .s-head {{ display: flex; align-items: center; gap: 14px; border-bottom: 3px solid #1e3a8a; padding-bottom: 12px; margin-bottom: 22px; }}
  .s-head .num {{ background: #1e3a8a; color: #fff; font-size: 18px; font-weight: 800; padding: 5px 14px; border-radius: 10px; }}
  .s-head h2 {{ font-size: 25px; font-weight: 800; color: #0f2c4c; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 20px; flex: 1; }}
  .card {{ background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 14px; padding: 20px 24px; }}
  .card h3 {{ font-size: 19px; font-weight: 800; color: #0f2c4c; margin-bottom: 10px; }}
  .card p, .card li {{ font-size: 16.5px; line-height: 1.75; color: #1e293b; }}
  .card ul {{ padding-right: 20px; }}
  .card li {{ margin-bottom: 8px; }}
  .dp-list li {{ font-size: 17px; margin-bottom: 12px; }}
  .accent-blue {{ border-right: 6px solid #2563eb; background: #eff6ff; }}
  .accent-indigo {{ border-right: 6px solid #4f46e5; background: #eef2ff; }}
  .accent-green {{ border-right: 6px solid #16a34a; background: #f0fdf4; }}
  .accent-amber {{ border-right: 6px solid #d97706; background: #fffbeb; }}
  .accent-red {{ border-right: 6px solid #dc2626; background: #fef2f2; }}
  .kpi-row {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px; }}
  .kpi {{ background: #eff6ff; border: 1.5px solid #93c5fd; border-radius: 14px; padding: 16px; text-align: center; }}
  .kpi strong {{ display: block; font-size: 26px; font-weight: 800; color: #1e3a8a; margin-bottom: 4px; }}
  .kpi span {{ font-size: 14.5px; color: #334155; font-weight: 600; }}
  .kpi-row.dark {{ width: 100%; max-width: 980px; margin-bottom: 24px; }}
  .kpi-row.dark .kpi {{ background: rgba(255,255,255,0.12); border-color: rgba(255,255,255,0.28); }}
  .kpi-row.dark .kpi strong {{ color: #6ee7b7; }}
  .kpi-row.dark .kpi span {{ color: #e2e8f0; }}
  .mt-12 {{ margin-top: 12px; }}
  .mt-16 {{ margin-top: 16px; }}
  .tbl {{ width: 100%; border-collapse: collapse; font-size: 15.5px; }}
  .tbl th {{ background: #1e3a8a; color: #fff; padding: 12px 14px; text-align: right; }}
  .tbl td {{ padding: 12px 14px; border-bottom: 1px solid #cbd5e1; line-height: 1.6; }}
  .tbl tr:nth-child(even) {{ background: #f8fafc; }}
  .tbl tr.hi {{ background: #dcfce7; }}
  .img-box {{ flex: 1; display: flex; align-items: center; justify-content: center; overflow: hidden; }}
  .img-box img {{ max-width: 100%; max-height: 570px; object-fit: contain; border-radius: 10px; border: 1px solid #e2e8f0; }}
  .img-box.tall img {{ max-height: 585px; }}
  .footer-note {{ font-size: 14px; color: #cbd5e1; margin-top: 10px; direction: ltr; font-family: "Segoe UI", Tahoma, sans-serif; }}
  code {{ font-family: "Consolas", "Segoe UI", monospace; direction: ltr; unicode-bidi: embed; background: #e2e8f0; padding: 1px 5px; border-radius: 4px; font-size: 13.5px; }}
  @media print {{
    body {{ background: #fff; }}
    .deck {{ padding: 0; gap: 0; display: block; }}
    .slide {{ box-shadow: none; margin: 0; }}
  }}
</style>
</head>
<body>
<div class="deck">
{''.join(slides)}
</div>
<script>
  // Keyboard navigation in browser mode
  let idx = 0;
  const all = document.querySelectorAll('.slide');
  document.addEventListener('keydown', (e) => {{
    if (e.key === 'ArrowLeft' || e.key === 'PageDown' || e.key === ' ') idx = Math.min(all.length - 1, idx + 1);
    if (e.key === 'ArrowRight' || e.key === 'PageUp') idx = Math.max(0, idx - 1);
    all[idx].scrollIntoView({{ behavior: 'smooth', block: 'center' }});
  }});
</script>
</body>
</html>"""


def main() -> None:
    html = build_html()
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Saved HTML deck: {OUT_HTML} ({OUT_HTML.stat().st_size} bytes)")

    subprocess.run(
        [
            EDGE,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--print-to-pdf-no-header",
            f"--print-to-pdf={OUT_PDF}",
            OUT_HTML.as_uri(),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"Exported Defense PDF: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes)")

    # Render Slide 1 preview PNG for visual inspection
    preview_png = OUT_DIR / "figures" / "_preview_slide1.png"
    subprocess.run(
        [
            EDGE,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--window-size=1280,720",
            f"--screenshot={preview_png}",
            OUT_HTML.as_uri(),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    print(f"Rendered Slide 1 preview: {preview_png}")


if __name__ == "__main__":
    main()

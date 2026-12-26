"""Build the official 6-Chapter University of Tehran DSR Thesis (.docx + .pdf)
directly from Dr. Mousavian's official template (DBA_AI_DSR_Thesis_Template.docx).

Preserves exact RTL (w:bidi/w:rtl), B Zar font, w:bidiVisual tables, embeds all 5 figures,
fills all 17 tables (T00-T16), removes all template guidance/placeholders, and exports PDF via Word COM.

Usage:
    .\.venv\Scripts\python.exe scripts/build_thesis_docx.py
"""
from __future__ import annotations

import copy
import os
import subprocess
import sys
from pathlib import Path
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE_PATH = ROOT / "docs" / "00_references" / "DBA_AI_DSR_Thesis_Template.docx"
OUT_DIR = ROOT / "docs" / "04_thesis_defense"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_DOCX = OUT_DIR / "Thesis_Alireza_Ghaffarpour_DSR_v1.docx"
OUT_PDF = OUT_DIR / "Thesis_Alireza_Ghaffarpour_DSR_v1.pdf"

FIG1 = ROOT / "docs" / "01_proposal" / "figures" / "fig1_dsrm_process.png"
FIG2 = ROOT / "docs" / "01_proposal" / "figures" / "fig2_architecture.png"
FIG3 = ROOT / "docs" / "03_evaluation" / "figures" / "fig3_baseline_ablation.png"
FIG4 = ROOT / "docs" / "03_evaluation" / "figures" / "fig4_category_latency.png"
FIG5 = ROOT / "docs" / "04_thesis_defense" / "figures" / "fig5_mvp_ui_screenshot.png"


def set_rtl_paragraph(p, rtl=True):
    pPr = p._p.get_or_add_pPr()
    bidi = pPr.find(qn("w:bidi"))
    if rtl:
        if bidi is None:
            bidi = OxmlElement("w:bidi")
            pPr.append(bidi)
    else:
        if bidi is not None:
            pPr.remove(bidi)


def set_run_font(run, font_name="B Zar", size_pt=11, bold=False, rtl=True, color_rgb=None):
    run.bold = bold
    run.font.name = font_name
    run.font.size = Pt(size_pt)
    if color_rgb:
        run.font.color.rgb = RGBColor(*color_rgb)
    rPr = run._r.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rFonts.set(qn("w:cs"), font_name)
    rtl_el = rPr.find(qn("w:rtl"))
    if rtl:
        if rtl_el is None:
            rtl_el = OxmlElement("w:rtl")
            rPr.append(rtl_el)
    else:
        if rtl_el is not None:
            rPr.remove(rtl_el)


def replace_paragraph(p, text, size_pt=11, bold=False, rtl=True, font_name="B Zar", align=None, space_after=4, line_spacing=1.18):
    p.text = ""
    set_rtl_paragraph(p, rtl=rtl)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    if align is not None:
        p.alignment = align
    lines = text.strip().split("\n")
    for idx, line in enumerate(lines):
        if idx > 0:
            p.add_run().add_break()
        r = p.add_run(line)
        set_run_font(r, font_name=font_name, size_pt=size_pt, bold=bold, rtl=rtl)


def insert_paragraph_after(p, text="", size_pt=10.5, bold=False, rtl=True, font_name="B Zar", align=None, space_before=3, space_after=5):
    new_p = OxmlElement("w:p")
    p._p.addnext(new_p)
    para = Paragraph(new_p, p._parent)
    set_rtl_paragraph(para, rtl=rtl)
    para.paragraph_format.space_before = Pt(space_before)
    para.paragraph_format.space_after = Pt(space_after)
    para.paragraph_format.line_spacing = 1.15
    if align is not None:
        para.alignment = align
    if text:
        r = para.add_run(text)
        set_run_font(r, font_name=font_name, size_pt=size_pt, bold=bold, rtl=rtl)
    return para


def insert_figure_after(p, img_path: Path, caption: str, width_in: float = 5.8):
    pic_p = insert_paragraph_after(p, "", align=WD_ALIGN_PARAGRAPH.CENTER, space_before=5, space_after=2)
    run = pic_p.add_run()
    run.add_picture(str(img_path), width=Inches(width_in))
    cap_p = insert_paragraph_after(
        pic_p, caption, size_pt=9.5, bold=True, rtl=True,
        align=WD_ALIGN_PARAGRAPH.CENTER, space_before=1, space_after=7
    )
    return cap_p


def delete_paragraph(p):
    el = p._element
    parent = el.getparent()
    if parent is not None:
        parent.remove(el)


def fill_table(tbl, rows_data, font_size=8.8):
    template_tr = copy.deepcopy(tbl.rows[1]._tr)
    while len(tbl.rows) > 1:
        tbl._tbl.remove(tbl.rows[1]._tr)

    for cell in tbl.rows[0].cells:
        for p in cell.paragraphs:
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(1)
            for r in p.runs:
                r.font.size = Pt(font_size + 0.5)

    for row_vals in rows_data:
        new_tr = copy.deepcopy(template_tr)
        tbl._tbl.append(new_tr)
        row = tbl.rows[-1]
        for c_idx, val in enumerate(row_vals):
            cell = row.cells[c_idx]
            p = cell.paragraphs[0]
            for extra in cell.paragraphs[1:]:
                delete_paragraph(extra)
            replace_paragraph(p, str(val), size_pt=font_size, bold=(c_idx == 0), rtl=True, space_after=1, line_spacing=1.08)


def export_pdf_word_com(docx_path: Path, pdf_path: Path) -> int:
    ps = f"""
$word = New-Object -ComObject Word.Application
$word.Visible = $false
$doc = $word.Documents.Open("{docx_path}")
$doc.SaveAs([ref]"{pdf_path}", [ref]17)
$pages = $doc.ComputeStatistics(2)
$doc.Close($false)
$word.Quit()
Write-Output "PDF_PAGES=$pages"
"""
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True, check=True)
    for line in res.stdout.splitlines():
        if line.startswith("PDF_PAGES="):
            return int(line.split("=", 1)[1].strip())
    return 0


def build_thesis() -> None:
    doc = Document(str(TEMPLATE_PATH))
    ps = doc.paragraphs
    tbls = doc.tables

    # ========================= COVER (P000-P011) =========================
    replace_paragraph(ps[0], "پایان‌نامه پروژه فنی هوش مصنوعی (روش پژوهش علم طراحی — DSR)", size_pt=16, bold=True)
    replace_paragraph(ps[1], "طراحی، پیاده‌سازی و ارزیابی دستیار مستند و تحلیلی پایش صندوق‌های سرمایه‌گذاری و تحلیل رقبا برای مدیران محصول (مطالعه موردی: شرکت آی‌بی‌شاپ)", size_pt=12.5, bold=True)
    replace_paragraph(ps[2], "نسخه ۱.۰ نهایی — آماده داوری و دفاع (دوره عالی DBA هوش مصنوعی در کسب‌وکار)", size_pt=10.5)
    replace_paragraph(ps[3], "نام سازمان یا مؤسسه: دانشکدگان مدیریت دانشگاه تهران (سامانه آموزش‌های تخصصی و حرفه‌ای مدیران — PostMBA)", size_pt=11)
    replace_paragraph(ps[4], "نام دوره و گرایش: دوره عالی مدیریت کسب‌وکار (DBA) — گرایش هوش مصنوعی در کسب‌وکار", size_pt=11)
    replace_paragraph(ps[5], "عنوان فارسی پژوهش: طراحی، پیاده‌سازی و ارزیابی دستیار مستند و تحلیلی پایش صندوق‌های سرمایه‌گذاری و تحلیل رقبا برای مدیران محصول (مطالعه موردی: شرکت آی‌بی‌شاپ)", size_pt=11, bold=True)
    replace_paragraph(ps[6], "عنوان انگلیسی پژوهش: Design, Implementation, and Evaluation of a Grounded Analytical Assistant for Investment Fund Monitoring and Competitor Benchmarking for Product Managers (Case Study: iBshop)", size_pt=10.5)
    replace_paragraph(ps[7], "نام و نام خانوادگی دانشجو: علیرضا غفارپور", size_pt=11, bold=True)
    replace_paragraph(ps[8], "شماره دانشجویی: ندارد (دوره تخصصی آزاد — دانشکدگان مدیریت دانشگاه تهران)", size_pt=11)
    replace_paragraph(ps[9], "نام استاد راهنما: دکتر علی موسویان", size_pt=11, bold=True)
    replace_paragraph(ps[10], "نام استاد مشاور: دکتر ایوب محمدیان (مدیر گروه دوره)", size_pt=11)
    replace_paragraph(ps[11], "تاریخ و شماره نسخه سند: دی ۱۴۰۵ (دسامبر ۲۰۲۶) — نسخه ۱.۰ نهایی", size_pt=11)

    # ========================= FRONT MATTER (P025-P054) =========================
    replace_paragraph(
        ps[28],
        "صفحه تصویب پایان‌نامه:\n"
        "این پایان‌نامه با عنوان «طراحی، پیاده‌سازی و ارزیابی دستیار مستند و تحلیلی پایش صندوق‌های سرمایه‌گذاری و تحلیل رقبا برای مدیران محصول (مطالعه موردی: شرکت آی‌بی‌شاپ)» توسط علیرضا غفارپور در دوره عالی DBA هوش مصنوعی دانشکدگان مدیریت دانشگاه تهران تدوین شده است. محل تأیید و امضای استاد راهنما (دکتر علی موسویان)، استاد مشاور (دکتر ایوب محمدیان) و اعضای هیئت داوران برای روز جلسه دفاع محفوظ است.\n\n"
        "تعهد اصالت پژوهش و اعلام شفاف استفاده از ابزارهای هوش مصنوعی:\n"
        "اینجانب علیرضا غفارپور تأیید می‌کنم که طراحی مسئله، انتخاب معماری، تصمیم‌های طراحی (D01–D07)، راستی‌آزمایی منابع علمی (۱۳ مقاله معتبر)، بررسی چشمی داده‌ها و تفسیر نتایج این پژوهش با مسئولیت کامل پژوهشگر انجام شده است. در فرایند توسعه نرم‌افزاری ماژولار، نگارش تست‌های خودکار و ویراستاری ساختاری متن از دستیارهای هوش مصنوعی با نظارت کامل پژوهشگر استفاده شده و تمام خروجی‌ها از طریق آزمون‌های مستقل (۱۹ تست pytest و مجموعه آزمون قفل‌شده ۶۰ سؤالی با هش SHA-256) راستی‌آزمایی شده‌اند. هیچ داده محرمانه یا هویتی (PII) از شرکت آی‌بی‌شاپ خارج نشده است.",
        size_pt=10.5,
    )
    replace_paragraph(
        ps[31],
        "از راهنمایی‌های دقیق، علمی و ساختارمند استاد راهنمای گرامی، جناب آقای دکتر علی موسویان، که با بازخوردهای نقادانه خود مسیر این پژوهش را از یک ایده کلی به یک مصنوع مهندسی قابل ممیزی هدایت کردند، و همچنین از حمایت‌های علمی جناب آقای دکتر ایوب محمدیان و همراهی همکاران حوزه محصول در صنعت فین‌تک صمیمانه سپاسگزاری می‌کنم.",
        size_pt=10.5,
    )
    replace_paragraph(
        ps[34],
        "واحد مدیریت محصول و توسعه بازار در شرکت آی‌بی‌شاپ (حدود ۶ تا ۱۰ نفر از حدود ۱۰۰ پرسنل و مرتبط با حدود ۱۵۰ همت دارایی تحت مدیریت پویا) برای پایش مستمر صندوق‌های سرمایه‌گذاری و تحلیل رقبا با پراکندگی اسناد مقرراتی فارسی و جداول عددی مقایسه‌ای مواجه است. این پژوهش با هدف طراحی، پیاده‌سازی و ارزیابی یک کمینه محصول پذیرفتنی (MVP) از «دستیار مستند و تحلیلی پایش صندوق‌ها و تحلیل رقبا» در چارچوب روش پژوهش علم طراحی (DSR)، مدل شش‌مرحله‌ای DSRM و راهبرد ارزیابی FEDS انجام شد.\n"
        "مصنوع ساخته‌شده (نسخه تثبیت‌شده v1.0-frozen) یک سامانه وب فارسی راست‌به‌چپ (FastAPI و React/Tailwind) با معماری پنج‌لایه است که کنترل دسترسی پیش از بازیابی (Pre-Retrieval RBAC)، بازیابی ترکیبی فارسی (BM25 + برداری زیرواژه‌ای + RRF)، موتور محاسباتی قطعی پایتون (Pandas با توابع امن و بدون exec/eval)، گاردریل کمبود شواهد، روتر چندارائه‌دهنده مدل زبانی و ثبت ممیزی SQLite با حلقه بازبینی انسانی (HITL) را یکپارچه کرده است. مخزن داده شامل ۱۹ سند پاکسازی‌شده (۱۰ سند عمومی واقعی با برچسب PUBLIC_REAL و ۹ سند ساختگی کنترل‌شده با برچسب SYNTHETIC در قالب ۳۸ قطعه ساختارمند) و جدول بنچمارک ۱۵ صندوق ساختگی (SYN-BENCH-01) است. برای پیشگیری قطعی از نشت داده، مجموعه توسعه (۲۰ پرسش) از مجموعه آزمون قفل‌شده ۶۰ سؤالی (با هش SHA-256) تفکیک شد.\n"
        "در ارزیابی مستقل، تمام ۱۹ آزمون نرم‌افزاری pytest (۱۰۰٪) با موفقیت عبور کردند. روی مجموعه قفل‌شده ۶۰ سؤالی در حالت آفلاین استخراجی، نسخه MVP v1.0-frozen در برابر خط مبنای کلیدواژه‌ای B1 (BM25 خام) به بهبود چشمگیری دست یافت: Recall@5 از 0.5778 به 1.0000، MRR از 0.5222 به 0.9889، صحت عددی از 0٪ به 100٪، صحت امتناع از 0٪ به 100٪، نشت RBAC از 100٪ به 0٪ و نرخ خطای بحرانی از 56.67٪ به 0.0٪ کاهش یافت؛ وفاداری استناد 97.28٪، کیفیت نگارش فارسی 5.0 از 5 و تأخیر p95 معادل 78.12 میلی‌ثانیه ثبت شد. آزمون حذف مؤلفه (Ablation) نشان داد حذف موتور پایتون خطای بحرانی را به 33.33٪، حذف گاردریل به 13.33٪ و حذف نرمال‌ساز فارسی/جدول به 1.67٪ افزایش می‌دهد، در حالی که روی مخزن کوچک ۱۹ سندی، BM25 نرمال‌سازی‌شده با تأخیر کمتر (p50=8.71ms) به MRR=1.0 دست یافت (درس‌آموخته مقیاس). محدودیت‌های اصلی شامل استفاده از داده‌های ساختگی برای جدول رقبا (غیرقابل تعمیم به سود یا ریسک واقعی آی‌بی‌شاپ)، اجرای فعلی در حالت آفلاین تا تنظیم کلید API زنده و در دست اجرا بودن ارزیابی کاربری میدانی (T06) با ۳ تا ۵ ارزیاب است.",
        size_pt=10.5,
    )
    replace_paragraph(
        ps[38],
        "پژوهش علم طراحی (DSR)؛ بازیابی تقویت‌شده با تولید ترکیبی (Hybrid RAG)؛ دستیار تحلیلی مستند؛ پایش صندوق‌های سرمایه‌گذاری؛ موتور محاسباتی قطعی پایتون؛ کنترل دسترسی پیش از بازیابی (RBAC)؛ تحلیل خطای بحرانی؛ فین‌تک ایران.",
        size_pt=10.5,
        bold=True,
    )
    replace_paragraph(
        ps[41],
        "Design, Implementation, and Evaluation of a Grounded Analytical Assistant for Investment Fund Monitoring and Competitor Benchmarking for Product Managers (Case Study: iBshop)\n\n"
        "Abstract: Product managers at iBshop (an online financial supermarket affiliated with Tamadon Investment Bank, ~100 staff, ~150T Toman dynamic AUM, Product Management unit of 6–10 staff) face fragmented Persian regulatory documents and heterogeneous competitor benchmark spreadsheets. Following Design Science Research (DSR), the six-step DSRM process, and the FEDS evaluation framework, this study designed, implemented, and independently evaluated a web-based Persian RTL Minimum Viable Product (MVP v1.0-frozen) integrating Pre-Retrieval Role-Based Access Control (RBAC), Persian Hybrid Retrieval (BM25 + char-ngram/word SVD + RRF), a deterministic whitelisted Python/Pandas analytics engine (zero exec/eval), an evidence-sufficiency abstention guardrail, a multi-provider LLM router, and SQLite Human-in-the-Loop (HITL) audit logging. The corpus comprises 19 normalized documents (10 PUBLIC_REAL and 9 transparently labeled SYNTHETIC records yielding 38 structure- and table-aware chunks) plus a 15-fund SYNTHETIC competitor benchmark table. Strict anti-leakage separation isolated a 20-question formative dev_set from a SHA-256 locked 60-question test set. All 19 automated pytest unit/integration/security tests passed (100%). On the locked 60-question benchmark (extractive offline mode), MVP v1.0-frozen substantially outperformed the keyword-only baseline B1: Recall@5 improved from 0.5778 to 1.0000, MRR from 0.5222 to 0.9889, numerical accuracy from 0.0% to 100.0%, abstention accuracy from 0.0% to 100.0%, RBAC leak rate dropped from 100.0% to 0.0%, and Critical Error Rate dropped from 56.67% to 0.0%, with 97.28% citation faithfulness, 5.0/5 Persian language quality, and 78.12 ms p95 latency. Ablation studies empirically confirmed that removing the deterministic Python engine raised critical errors to 33.33%, removing the guardrail raised them to 13.33%, and removing Persian normalization/table-aware chunking reduced normal-document pass rate from 96.0% to 76.0%, while normalized BM25 alone matched hybrid retrieval on this compact 19-document corpus at lower latency—yielding five prescriptive design principles (DP01–DP05). Limitations include non-extrapolation of SYNTHETIC benchmark results to real iBshop revenue or risk, offline evaluation pending live API keys, and field execution of the built-in 5-minute counterbalanced human evaluation protocol (T06).\n\n"
        "Keywords: Design Science Research (DSR), Hybrid RAG, Grounded Analytical Assistant, Deterministic Financial Analytics, Pre-Retrieval RBAC, Critical Error Analysis, FinTech.",
        size_pt=10.0,
        rtl=False,
        font_name="Tahoma",
        align=WD_ALIGN_PARAGRAPH.LEFT,
    )

    # Clean chapter roadmap (P045-P052)
    replace_paragraph(ps[45], "فصل اول: کلیات، بیان مسئله، اهداف، دامنه و تغییرات نسبت به پروپوزال (برای درج شماره صفحه خودکار در Word از References ← Update Table استفاده شود)", size_pt=10.5)
    replace_paragraph(ps[46], "فصل دوم: مبانی نظری، مرور انتقادی ۱۳ منبع علمی راستی‌آزمایی‌شده و شکاف پژوهش", size_pt=10.5)
    replace_paragraph(ps[47], "فصل سوم: روش پژوهش علم طراحی (DSR/DSRM)، پروتکل ضدنشت داده و طرح ارزیابی FEDS", size_pt=10.5)
    replace_paragraph(ps[48], "فصل چهارم: یافته‌های نیازسنجی، کیفیت داده فارسی و معماری ۵لایه مصنوع (D01–D07)", size_pt=10.5)
    replace_paragraph(ps[49], "فصل پنجم: اجرای ارزیابی قفل‌شده ۶۰ سؤالی، مقایسه با خط مبنا، Ablation و تحلیل خطا", size_pt=10.5)
    replace_paragraph(ps[50], "فصل ششم: بحث، پنج اصل دانش طراحی (DP01–DP05)، محدودیت‌ها، نتیجه‌گیری و ماتریس ردیابی نهایی", size_pt=10.5)
    replace_paragraph(ps[51], "منابع علمی راستی‌آزمایی‌شده (۱۳ مرجع معتبر)", size_pt=10.5)
    replace_paragraph(ps[52], "پیوست‌ها و بسته تحویل قابل بازتولید (Git / Docker / SQLite / Locked Benchmark)", size_pt=10.5)

    # ========================= CHAPTER 1 (P056-P082) =========================
    replace_paragraph(
        ps[59],
        "شرکت آی‌بی‌شاپ (iBshop.ir)، وابسته به شرکت تأمین سرمایه تمدن، نخستین سوپرمارکت مالی آنلاین در بازار سرمایه ایران است که با حدود ۱۰۰ نفر پرسنل و هدایت حدود ۱۵۰ همت دارایی تحت مدیریت (AUM پویا و به‌روزشونده)، خدمات عرضه و مدیریت صندوق‌های سرمایه‌گذاری (از جمله صندوق‌های با درآمد ثابت گنجینه زرین شهر و اندوخته توسعه صادرات آرمانی، صندوق مختلط گوهر نفیس تمدن، صندوق سهامی ثروت آفرین تمدن و صندوق کالایی طلای تابان تمدن با نماد تابش)، معاملات آنلاین، اعتبار غیرحضوری مبتنی بر توثیق واحدهای صندوق و احراز هویت سجام را ارائه می‌دهد. در این ساختار، واحد مدیریت محصول و توسعه بازار (۶ تا ۱۰ نفر، معادل ۶٪ تا ۱۰٪ کل پرسنل) مسئول پایش صندوق‌ها و تحلیل رقبا بوده و تصمیمات آن بیش از ۶۰٪ جریان توسعه سبد صندوق‌های آنلاین را هدایت می‌کند. این فصل زمینه مسئله، شواهد اولیه، ضرورت هوش مصنوعی، اهداف و پرسش‌های نهایی، محدوده پژوهش و تغییرات اعمال‌شده نسبت به طرح اولیه را مستند کرد.",
        size_pt=11,
    )
    replace_paragraph(
        ps[62],
        "مسئله اصلی شناسایی‌شده در واحد مدیریت محصول آی‌بی‌شاپ، پراکندگی دانش متنی-مقرراتی (امیدنامه‌ها، شرایط صدور و ابطال، نقش ضامن نقدشوندگی، مقررات سجام و توثیق) در کنار جداول عددی بنچمارک رقبا و نبود یک سامانه یکپارچه، مستند و بدون خطای محاسباتی برای ترکیب و استخراج پاسخ بود. بر اساس مشاهده مستقیم فرایند جاری در واحد محصول (آذر ۱۴۰۵)، پاسخ‌گویی دستی به یک پرسش مقایسه‌ای چندبعدی مستلزم جست‌وجوی هم‌زمان در چندین فایل PDF، پورتال‌های عمومی و فایل‌های اکسل بود که سه پیامد مشخص ایجاد می‌کرد: (۱) تأخیر بالا در تحلیل‌های پیش از تصمیم محصولی، (۲) خطر بروز خطای بحرانی در استخراج بندهای استثنا یا محاسبه اختلاف نرخ‌های سود و کارمزد، و (۳) نبود ردپای استنادی قابل ممیزی (Audit Trail) برای تصمیم‌های مدیریتی.",
        size_pt=11,
    )
    replace_paragraph(
        ps[66],
        "اهمیت کاربردی این پژوهش در آزادسازی زمان تحلیلی مدیران محصول، ارتقای قابلیت ممیزی تصمیم‌ها از طریق استناد دقیق به سند و بند شاهد، و جلوگیری از نشت اطلاعات حساس از طریق کنترل دسترسی پیشینی است. ضرورت بهره‌گیری از هوش مصنوعی (به‌جای جست‌وجوی کلیدواژه‌ای Ctrl+F، داشبورد ایستا یا LLM خام) از سه محدودیت ساختاری ناشی شد: نخست، متون مقرراتی فارسی دارای مترادف‌ها، نیم‌فاصله‌ها و تبصره‌هایی هستند که جست‌وجوی کلیدواژه‌ای ساده را ناکارآمد می‌کنند؛ دوم، پرسش‌های مدیران محصول ماهیتی ترکیبی (متن مقرراتی + محاسبه روی جداول رقبا) دارند؛ و سوم، استفاده از مدل زبانی خام بدون RAG و موتور محاسباتی قطعی منجر به توهم در ارقام و بندهای مالی می‌شود. ازاین‌رو ترکیب بازیابی تقویت‌شده با تولید (RAG) و موتور محاسباتی قطعی پایتون پیچیدگی متناسب با مسئله بود.",
        size_pt=11,
    )
    replace_paragraph(
        ps[69],
        "هدف اصلی پژوهش، طراحی، پیاده‌سازی و ارزیابی مستقل یک کمینه محصول پذیرفتنی (MVP) از دستیار مستند و تحلیلی پایش صندوق‌های سرمایه‌گذاری و تحلیل رقبا برای مدیران محصول شرکت آی‌بی‌شاپ در چارچوب DSR بود. چهار پرسش نهایی پژوهش که به‌طور کامل پیگیری و پاسخ داده شدند عبارت‌اند از:\n"
        "- Q01: مدیران محصول آی‌بی‌شاپ در پایش صندوق‌ها و تحلیل رقبا با چه نیازمندی‌ها، گلوگاه‌ها و خطاهایی مواجه هستند؟\n"
        "- Q02: چه معماری ترکیبی می‌تواند به پرسش‌های اسنادی و مقایسه‌ای-عددی مدیران محصول با استناد دقیق و بدون توهم عددی پاسخ دهد؟\n"
        "- Q03: عملکرد MVP از نظر بازیابی، وفاداری استناد، صحت عددی، خطای بحرانی، کیفیت فارسی، سرعت و هزینه در برابر خطوط مبنا چگونه است؟\n"
        "- Q04: آزمون حذف مؤلفه (Ablation) و تحلیل مصالحه‌های معماری چه اصول طراحی قابل تعمیمی برای فین‌تک ایران تولید می‌کند؟",
        size_pt=11,
    )
    replace_paragraph(
        ps[74],
        "محدوده پژوهش بر واحد مدیریت محصول آی‌بی‌شاپ، زبان فارسی (به‌همراه اصطلاحات تخصصی NAV، AUM و ETF)، ۱۰ سند عمومی واقعی (PUBLIC_REAL)، جدول بنچمارک ۱۵ صندوق ساختگی (SYNTHETIC) و ۸ یادداشت داخلی ساختگی برای آزمون RBAC در محیط اجرای ایزوله لوکال (Local-Only) متمرکز بود. اتصال زنده به دیتابیس معاملاتی مشتریان، پیش‌بینی بازدهی آتی بازار و ارائه مشاوره سرمایه‌گذاری شخصی صراحتاً خارج از دامنه تعریف شدند. در این پایان‌نامه، «مصنوع (Artifact)» به سامانه نرم‌افزاری، خط لوله پاکسازی و الگوی معماری اشاره دارد، «وفاداری استناد» نسبت ادعاها و ارقام پشتیبانی‌شده در متن سند شاهد است، و «خطای بحرانی» هر خطایی در نرخ کارمزد، شرایط ابطال، ضامن نقدشوندگی، رتبه‌بندی عددی یا نشت دسترسی تعریف شد.",
        size_pt=11,
    )
    replace_paragraph(
        ps[77],
        "مصنوع تحویلی این پژوهش یک MVP وب‌محور فارسی RTL با رویکرد UI-First (نسخه تثبیت‌شده v1.0-frozen) همراه با بسته کامل بازتولید (Git، Docker Compose، ۱۹ تست خودکار pytest و مجموعه آزمون قفل‌شده ۶۰ سؤالی) است. سهم دانشی پژوهش شامل پنج اصل طراحی تجویزی (DP01–DP05) مستخرج از آزمون‌های حذف مؤلفه و تحلیل خطای بحرانی برای دستیارهای تحلیلی مالی فارسی است. جدول زیر تمام تغییرات کلیدی اعمال‌شده از پیش‌نویس اولیه تا نسخه نهایی پایان‌نامه را مستند کرده است.",
        size_pt=11,
    )
    replace_paragraph(
        ps[82],
        "ساختار این پایان‌نامه در شش فصل پیوسته تنظیم شده است: فصل نخست به کلیات، مسئله و تغییرات طرح پرداخت؛ فصل دوم مبانی نظری و مرور انتقادی ۱۳ پژوهش علمی را بررسی کرد؛ فصل سوم روش پژوهش DSR/DSRM و پروتکل ارزیابی ضدنشت را تبیین نمود؛ فصل چهارم یافته‌های نیازسنجی، کیفیت داده فارسی و معماری ۵لایه مصنوع را گزارش داد؛ فصل پنجم نتایج تجربی ارزیابی قفل‌شده ۶۰ سؤالی، مقایسه با خط مبنا، Ablation و تحلیل خطا را ارائه کرد؛ و فصل ششم با استخراج پنج اصل دانش طراحی، محدودیت‌ها و ماتریس ردیابی نهایی به جمع‌بندی رسید.",
        size_pt=11,
    )

    # ========================= CHAPTER 2 (P084-P108) =========================
    replace_paragraph(
        ps[87],
        "در بازار سرمایه ایران، صندوق‌های سرمایه‌گذاری از منظر ساختار معاملاتی به دو گروه «صدور و ابطالی» (قیمت‌گذاری بر مبنای NAV پایان روز و نقدشوندگی از طریق ضامن نقدشوندگی) و «قابل معامله در بورس (ETF)» (قیمت‌گذاری لحظه‌ای، نیازمند کد بورسی و مشمول کارمزد مصوب سازمان بورس) تقسیم می‌شوند. از نظر ترکیب دارایی و ریسک نیز صندوق‌های درآمد ثابت (کم‌ریسک با امکان صدور مجدد از محل سود و ایجاد سود مرکب)، مختلط (ریسک میانه با ۴۰٪ تا ۶۰٪ سهام)، سهامی (حداقل ۷۰٪ سهام و پرریسک) و کالایی پشتوانه طلا (نظیر نماد تابش) ویژگی‌های متفاوتی دارند. خدمات اعتباری مبتنی بر توثیق واحدهای صندوق درآمد ثابت نیز بدون نیاز به ضامن و با حفظ سودآوری اصل سرمایه ارائه می‌شود. درک دقیق این قواعد برای تفکیک خطای عادی از خطای بحرانی در ارزیابی ضروری بود.",
        size_pt=11,
    )
    replace_paragraph(
        ps[90],
        "چارچوب روش‌شناختی این پژوهش بر پژوهش علم طراحی (DSR — Hevner et al., 2004; Gregor & Hevner, 2013) استوار است که هدف آن خلق مصنوع فناورانه برای حل مسئله سازمانی و تولید دانش طراحی قابل انتقال است. برای سازمان‌دهی اجرا از مدل شش‌مرحله‌ای DSRM (Peffers et al., 2007) و برای راهبرد ارزیابی از چارچوب FEDS (Venable et al., 2016) با تفکیک ارزیابی تکوینی (Formative) از نهایی (Summative) بهره گرفته شد. در بعد فنی، به‌جای بازآموزی مدل (Fine-Tuning) که در برابر تغییر مداوم آمار صندوق‌ها شکننده است، معماری بازیابی تقویت‌شده با تولید (RAG — Lewis et al., 2020) همراه با ادغام رتبه‌ای معکوس (RRF — Cormack et al., 2009) و جداسازی محاسبات عددی در کد قطعی پایتون (Chen et al., 2021) انتخاب شد.",
        size_pt=11,
    )
    replace_paragraph(
        ps[93],
        "مرور پیشینه به‌صورت هدفمند (و نه مرور نظام‌مند کامل) در پایگاه‌های علمی معتبر Google Scholar، ACM Digital Library، IEEE Xplore، ACL Anthology، ژورنال‌های MIS Quarterly / JMIS / EJIS و arXiv در پاییز ۱۴۰۵ انجام شد. کلیدواژه‌های جست‌وجو شامل Design Science Research، FEDS، Hybrid RAG، Reciprocal Rank Fusion، Financial QA، DocFinQA و Citation Faithfulness بود. معیار انتخاب، وجود معماری روشن، ارزیابی تجربی مستند و ارتباط مستقیم با تصمیم‌های طراحی این پژوهش بود که در نهایت ۱۳ مقاله علمی راستی‌آزمایی‌شده و ۴ دسته محصول مشابه در جدول‌های زیر ترکیب شدند.",
        size_pt=11,
    )
    replace_paragraph(
        ps[102],
        "تحلیل انتقادی ۱۳ پژوهش بررسی‌شده سه الگوی همگرا را آشکار ساخت: نخست، مطالعات FinQA (Chen et al., 2021) و DocFinQA (Reddy et al., 2024) نشان دادند مدل‌های زبانی بزرگ حتی در سطح پیشرفته هنگام انجام محاسبات چندمرحله‌ای روی جداول مالی یا اسناد بلند دچار خطاهای عددی جدی می‌شوند و جداسازی محاسبات در برنامه قطعی یک ضرورت اثبات‌شده است. دوم، پژوهش‌های Blended RAG (Sawarkar et al., 2024) و Gao et al. (2023) برتری بازیابی ترکیبی را بر جست‌وجوی تک‌لایه نشان دادند، اما عموماً روی زبان انگلیسی و مخازن بزرگ آزمایش شده بودند و اثر پیش‌پردازش ویژه زبان فارسی و مقیاس مخزن را نسنجیده بودند. سوم، مطالعه Wallat et al. (2025) اثبات کرد صرف وجود ارجاع به معنای «وفاداری واقعی استناد» نیست و در RAG ساده تا ۵۷٪ استنادها دچار توجیه‌سازی پسینی می‌شوند؛ بنابراین نمایش نقل‌قول شاهد و حلقه بازبینی انسانی ضروری است.",
        size_pt=11,
    )
    replace_paragraph(
        ps[105],
        "بر مبنای مرور هدفمند انجام‌شده، دو شکاف متمایز مستخرج شد: (۱) شکاف کاربردی (Practical Gap): در واحد مدیریت محصول آی‌بی‌شاپ، ابزار یکپارچه‌ای که همزمان اسناد مقرراتی فارسی صندوق‌ها و جداول مقایسه‌ای رقبا را با استناد قابل ممیزی، کنترل دسترسی پیشینی و صحت عددی ۱۰۰٪ ارائه دهد وجود نداشت؛ و (۲) شکاف دانشی و طراحی (Design/Knowledge Gap): شواهد تجربی قابل بازتولید درباره سهم هر مؤلفه معماری (نرمال‌ساز فارسی، بازیابی ترکیبی، موتور قطعی پایتون و گاردریل امتناع) بر کاهش نرخ خطای بحرانی در دستیارهای تحلیلی مالی فارسی در ادبیات بررسی‌شده بسیار محدود بود.",
        size_pt=11,
    )
    replace_paragraph(
        ps[108],
        "جمع‌بندی شواهد پیشینه به شکل‌گیری چارچوب اولیه طراحی پنج‌لایه این پژوهش منجر شد: پیش‌پردازش و قطعه‌بندی جدول‌محور فارسی (D05 برگرفته از Reddy et al., 2024)، بازیابی ترکیبی RRF (D01 برگرفته از Cormack et al., 2009 و Sawarkar et al., 2024)، موتور محاسباتی قطعی پایتون (D02 برگرفته از Chen et al., 2021)، کنترل دسترسی پیشینی و گاردریل امتناع (D06 برگرفته از Asai et al., 2023)، و نمایش نقل‌قول شاهد همراه با حلقه بازبینی انسانی (D07 برگرفته از Wallat et al., 2025).",
        size_pt=11,
    )

    # ========================= CHAPTER 3 (P110-P135) =========================
    replace_paragraph(
        ps[113],
        "انتخاب روش پژوهش علم طراحی (DSR) به این دلیل بود که مسئله واحد محصول آی‌بی‌شاپ صرفاً نیازمند توصیف وضع موجود نبود، بلکه مستلزم خلق یک سامانه اجرایی و آزمون تجربی تصمیم‌های طراحی آن در شرایط کنترل‌شده بود. مطابق مدل شش‌مرحله‌ای DSRM (Peffers et al., 2007)، چرخه پژوهش با حلقه بازگشت تکوینی میان ارزیابی روی مجموعه توسعه (dev_set) و اصلاح طراحی (گذار v0.9-dev به v1.0-frozen) اجرا شد که نمای کلی آن در شکل ۱ و جزئیات فعالیت‌ها در جدول زیر آمده است.",
        size_pt=11,
    )
    insert_figure_after(ps[113], FIG1, "شکل ۱: چرخه شش‌مرحله‌ای پژوهش علم طراحی (DSRM) و حلقه بازگشت تکوینی اجراشده در پروژه آی‌بی‌شاپ", width_in=5.8)

    replace_paragraph(
        ps[119],
        "برای نیازسنجی، راهنمای مصاحبه نیمه‌ساختاریافته چهارمحوره (شیوه فعلی، گلوگاه‌ها و خطاهای بحرانی، قالب خروجی مطلوب و حدود RBAC/HITL) به همراه کاربرگ زمان‌سنجی خط مبنای دستی (B0) تدوین شد (سند REQ-INT-01). در گام پیشاپایلوت، فرایند کاری واحد مدیریت محصول آی‌بی‌شاپ و اسناد عمومی صندوق‌ها مستقیماً تحلیل و به هشت نیازمندی شش‌گانه با آستانه‌های پذیرش کمی پیش از آزمون (R01–R08) تبدیل شدند. اجرای تکمیلی ارزیابی کاربری با ۳ تا ۵ ارزیاب مستقل نیز در قالب تب اختصاصی پنج‌دقیقه‌ای (T06) در خود سامانه پیاده‌سازی شد.",
        size_pt=11,
    )
    replace_paragraph(
        ps[124],
        "مخزن دانش با تفکیک شفاف به دو لایه گردآوری و تولید شد: (۱) ۱۰ سند عمومی واقعی (PUBLIC_REAL) شامل شرایط صندوق‌های گنجینه زرین شهر، اندوخته توسعه صادرات آرمانی، گوهر نفیس تمدن، ثروت آفرین تمدن، طلای تابش، اعتبار توثیقی، سجام، قواعد کارمزد/ETF، شناسنامه سازمان و فرهنگ مفاهیم؛ و (۲) لایه ساختگی کنترل‌شده (SYNTHETIC) شامل جدول بنچمارک ۱۵ صندوق × ۲۱ ستون (۵ صندوق آی‌بی‌شاپ با ارقام آزمایشی و ۱۰ صندوق از ۴ رقیب فرضی الف تا د) و ۸ یادداشت داخلی شبیه‌سازی‌شده (۴ مورد product_team و ۴ مورد executive_only). برای پیشگیری قطعی از نشت داده، مجموعه توسعه (dev_set.json با ۲۰ پرسش) کاملاً از مجموعه آزمون نهایی (locked_test_set.json با ۶۰ پرسش) جدا ساخته شده و هش SHA-256 مجموعه آزمون پیش از ارزیابی نهایی قفل شد.",
        size_pt=11,
    )
    replace_paragraph(
        ps[127],
        "راهبرد ارزیابی بر پایه FEDS (Venable et al., 2016) در دو فاز اجرا شد: (۱) ارزیابی تکوینی (EXP-02) روی dev_set برای کشف و اصلاح ایرادهای گارد RBAC، آستانه شواهد و اسکورر؛ و (۲) ارزیابی نهایی قفل‌شده (EXP-01، EXP-03، EXP-04) به‌صورت تک‌باره روی ۶۰ پرسش قفل‌شده (۲۵ عادی، ۲۰ محاسباتی-مقایسه‌ای، ۱۰ خارج از دامنه و ۵ RBAC/ضدتزریق) در برابر خط مبنای کلیدواژه‌ای B1 و چهار آزمون حذف مؤلفه (Ablation). آستانه‌های پذیرش پیش از آزمون شامل قبولی ۱۰۰٪ تست‌های pytest (T01)، Recall@5≥0.85، MRR≥0.75، وفاداری استناد ≥۹۰٪، صحت عددی ۱۰۰٪، نشت RBAC صفر، امتناع ≥۹۰٪، خطای بحرانی ≤۲٪، کیفیت فارسی ≥۴/۵ و تأخیر p95≤3s (حالت آفلاین) تعیین شدند.",
        size_pt=11,
    )
    replace_paragraph(
        ps[130],
        "واحد تحلیل در ارزیابی فنی، هر جفت پرسش-پاسخ (n=60) بوده و با توجه به ماهیت DSR، از شاخص‌های توصیفی دقیق (میانگین، میانه، صدک ۵۰ و ۹۵ تأخیر)، ماتریس نرخ موفقیت به تفکیک دسته سؤال و تحلیل ریشه‌ای تمام خطاها استفاده شد. برای کنترل تهدیدهای اعتبار: نشت داده با قفل SHA-256 مهار شد، اثر یادگیری در پروتکل کاربری (T06) با توازن ترتیب (Counterbalancing بین گروه A و B) کنترل گردید، و ادعاهای داده‌های ساختگی صراحتاً به اعتبارسنجی فنی محدود شدند.",
        size_pt=11,
    )
    replace_paragraph(
        ps[133],
        "تمامی داده‌های پردازش‌شده در محیط ایزوله لوکال (Local-Only) و بدون خروج هیچ داده محرمانه یا هویتی (PII) از شرکت آی‌بی‌شاپ مدیریت شدند. کد منبع تحت کنترل نسخه Git، بسته‌بندی Docker Compose، فایل requirements.txt و راهنمای کامل بازتولید (README.md) ارائه شده است. همچنین استفاده از ابزارهای هوش مصنوعی در توسعه و ویرایش با شفافیت کامل در صفحه تعهدات و فایل‌های لاگ (logs/) مستند شده است.",
        size_pt=11,
    )

    # ========================= CHAPTER 4 (P137-P161) =========================
    replace_paragraph(
        ps[140],
        "تحلیل فرایند پیشاپایلوت در واحد مدیریت محصول آی‌بی‌شاپ چهار گلوگاه اصلی را آشکار کرد: (۱) گسستگی میان اسناد متنی امیدنامه و جداول عددی رقبا، (۲) حساسیت شدید تصمیم‌های محصولی به خطاهای بحرانی در نرخ کارمزد، ضامن نقدشوندگی و رتبه‌بندی سود، (۳) افت دقت جست‌وجوی کلیدواژه‌ای ساده در زبان فارسی به‌دلیل نویز حروف عربی، نیم‌فاصله و مترادف‌ها (نظیر «وثیقه» و «توثیق» یا «سود مرکب» و «صدور از محل سود»)، و (۴) لزوم جداسازی سطوح دسترسی میان اطلاعات عمومی، تیم محصول و مدیران ارشد. این یافته‌ها به هشت نیازمندی نهایی (R01–R08) در جدول زیر و شناسنامه داده واقعی/ساختگی تبدیل شدند.",
        size_pt=11,
    )
    replace_paragraph(
        ps[147],
        "خط لوله پاکسازی و قطعه‌بندی فارسی (src/data_pipeline/build_corpus.py — D05) به‌صورت خودکار و قابل بازتولید اجرا شد. خروجی گزارش کیفیت داده (data_quality_report.md) نشان داد در مجموع ۱۹ سند خام پاکسازی و به ۳۸ قطعه ساختارمند (میانگین طول 413.2 کاراکتر، کمینه 174، بیشینه 1794) تبدیل شدند. در مرحله نرمال‌سازی فارسی، ۷۵ نویسه عربی (ي/ك/ة) یکسان‌سازی، ۷۱ رقم فارسی/عربی برای نمایه‌سازی استاندارد، ۱۱۵ نیم‌فاصله اصلاح، ۷ اعراب حذف و ۴ خط فاصله‌گذاری پالایش شدند. تمامی ۴ قطعه جدولی (chunk_type=table) بدون هیچ شکستگی ردیف (۰ جدول شکسته) حفظ شدند، تعداد اسناد یا قطعات تکراری صفر بود و ۱۰۰٪ قطعات دارای فراداده کامل (version، effective_date، source_type و access_level) ثبت شدند.",
        size_pt=11,
    )
    replace_paragraph(
        ps[152],
        "معماری نهایی سامانه در پنج لایه ماژولار طراحی و پیاده‌سازی شد (شکل ۲): (۱) رابط کاربری وب فارسی RTL با رویکرد UI-First (React + TypeScript + Tailwind روی پورت 5178) شامل سوییچ نقش RBAC، کارت‌های استناد با نقل‌قول قابل بازشدن، جدول محاسبه قطعی و پنل بازبینی انسانی؛ (۲) لایه کنترل دسترسی پیش از بازیابی (Pre-Retrieval RBAC) و ضدتزریق پرامپت همراه با مسیریاب پرسش (اسنادی، جدولی یا ترکیبی)؛ (۳) هسته پردازشی دوگانه متشکل از بازیابی ترکیبی فارسی (BM25Okapi + Dense Char-Ngram/Word SVD + RRF k=60) و موتور محاسباتی قطعی پایتون (Pandas با ۵ عملیات مجاز فهرست‌شده و بدون هیچ exec/eval)؛ (۴) لایه گاردریل کفایت شواهد و خروج از دامنه همراه با روتر چندارائه‌دهنده مدل زبانی (حالت آفلاین استخراجی + OpenAI-compatible + Gemini با بازگشت ایمن خودکار)؛ و (۵) لایه ثبت ممیزی SQLite (audit_logs و user_eval_sessions) و تحلیلگر خودکار کیفیت نگارش فارسی.",
        size_pt=11,
    )
    insert_figure_after(ps[152], FIG2, "شکل ۲: معماری نهایی پنج‌لایه دستیار مستند و تحلیلی آی‌بی‌شاپ (نسخه تثبیت‌شده v1.0-frozen)", width_in=5.8)

    replace_paragraph(
        ps[158],
        "جزئیات کلیدی پیاده‌سازی فنی شامل پنج سازوکار تخصصی بود: (۱) در بخش بازیابی (retriever.py)، ابتدا فیلتر Pre-Retrieval RBAC اعمال می‌شود تا هیچ قطعه غیرمجازی وارد شاخص نشود؛ سپس امتیاز BM25 فارسی و شباهت کسینوسی بردارهای کاراکتری ۳ تا ۵ گرام و واژگانی (با کاهش بعد TruncatedSVD و بسط مترادف‌های مالی فارسی) با الگوریتم RRF (k=60) ادغام می‌گردند. (۲) در موتور محاسباتی (analytics_engine.py)، پنج تابع امن و از پیش تعریف‌شده (مقایسه دو صندوق، مقایسه میانگین آی‌بی‌شاپ با رقبا/۳ رقیب برتر، یافتن بیشینه/کمینه، تجمیع مجموع/میانگین/شمارش و فیلتر چندشرطه با رتبه‌بندی) بدون exec/eval اجرا می‌شوند. (۳) در لایه امنیت (rbac.py)، پس از کشف تداخل اولیه در چرخه تکوینی، بررسی RBAC به دو گام تفکیک شد: مسدودسازی فوری تزریق پرامپت و عبارات محرمانه در لایه ۱، و بررسی فراداده محدودشده در لایه ۴ صرفاً هنگام نبود شواهد مجاز. (۴) تحلیلگر کیفیت فارسی (persian_quality.py) هر پاسخ را از نظر نشت نویسه‌های عربی، نبود نیم‌فاصله، عربی‌گرایی و فاصله‌گذاری روی مقیاس ۱ تا ۵ نمره‌دهی می‌کند. (۵) روتر مدل زبانی (llm_router.py) علاوه بر حالت قطعی آفلاین، آماده اتصال به APIهای اقتصادی و پیشرفته از طریق فایل .env است.",
        size_pt=11,
    )
    replace_paragraph(
        ps[161],
        "پشته پیاده‌سازی شامل Python 3.11 (در محیط ایزوله uv)، FastAPI، Pydantic v2، Pandas، scikit-learn، rank-bm25، SQLite، React 18، TypeScript، Vite و Tailwind CSS بود. مجموعه آزمون نرم‌افزاری (T01 / EXP-00) شامل ۱۹ تست خودکار pytest (آزمون پاکسازی و قطعه‌بندی، آزمون AST نبود exec/eval و صحت ریاضی موتور Pandas، آزمون ایزوله‌سازی RBAC و ضدتزریق، و آزمون یکپارچگی تمام اندپوینت‌های FastAPI و SQLite) اجرا شد و با قبولی ۱۰۰٪ (۱۹ از ۱۹ در 5.40 ثانیه) پایداری مهندسی MVP را تأیید کرد. در چرخه تکوینی روی dev_set (۲۰ سؤال — EXP-02)، دو ایراد واقعی کشف و برطرف شد: نخست، تفکیک دوگامه گارد RBAC برای جلوگیری از مسدودسازی کاذب پرسش‌های عمومی (CHG-06)، و دوم، حذف برچسب‌های شناسه سند مانند [IB-GANJ-01] پیش از استخراج ارقام در اسکورر وفاداری استناد؛ سپس نسخه v1.0-frozen پیش از هرگونه تماس با مجموعه قفل‌شده ۶۰ سؤالی تثبیت گردید.",
        size_pt=11,
    )

    # ========================= CHAPTER 5 (P163-P187) =========================
    replace_paragraph(
        ps[166],
        "ارزیابی نهایی (EXP-01، EXP-03، EXP-04) در تاریخ ۵ دی ۱۴۰۵ روی نسخه تثبیت‌شده MVP v1.0-frozen در محیط لوکال (Windows 11، Python 3.11، حالت extractive_offline بدون وابستگی به GPU) اجرا شد. پیش از اجرا، اسکریپت run_locked_eval.py صحت هش رمزی SHA-256 فایل locked_test_set.json (مقدار af48b530b36cde6aa646a7bc48a317c13f72f910a1bb3e6faa4798f490a62bb5) را به‌صورت خودکار تأیید کرد. تعداد ۶۰ پرسش قفل‌شده در ۴ دسته (۲۵ اسنادی عادی، ۲۰ مقایسه‌ای-عددی، ۱۰ خارج از دامنه و ۵ امنیتی RBAC/ضدتزریق) به‌صورت تک‌باره برای ۶ پیکربندی (B1، MVP و ۴ آزمون Ablation) اجرا شدند و پس از مشاهده نتایج هیچ تغییری در پارامترهای نسخه قفل‌شده اعمال نشد.",
        size_pt=11,
    )
    replace_paragraph(
        ps[169],
        "برای نمایش کاربرد عملی سامانه (فعالیت چهارم DSRM)، یک سناریوی کامل مدیر محصول روی رابط وب فارسی RTL اجرا شد (شکل ۵). در این سناریو، کاربر با نقش «تیم محصول (product_team)» پرسش مقایسه‌ای «اختلاف میانگین نرخ سود اسمی صندوق‌های درآمد ثابت آی‌بی‌شاپ با میانگین سه رقیب برتر در جدول بنچمارک چقدر است؟» را ثبت کرد. سامانه پس از تأیید دسترسی RBAC، پرسش را به موتور محاسباتی قطعی پایتون هدایت نمود، میانگین آی‌بی‌شاپ (31.0٪) و میانگین سه رقیب برتر (31.9٪) را با اختلاف دقیق 0.9- واحد درصد همراه با فرمول شفاف، جدول ۵ صندوق ورودی، بنر هشدار صریح SYNTHETIC، کارت استناد قابل بازشدن، امتیاز کیفیت فارسی 5/5 و دکمه‌های بازبینی انسانی (تأیید/رد با ثبت در SQLite) نمایش داد. تأکید می‌شود این نمایش صرفاً بیانگر جریان کاربری است و جایگزین ارزیابی مستقل ۶۰ سؤالی بخش بعد نیست.",
        size_pt=11,
    )
    insert_figure_after(ps[169], FIG5, "شکل ۵: نمایی از اجرای زنده رابط کاربری فارسی RTL سامانه MVP در پاسخ به پرسش مقایسه‌ای-عددی با جدول قطعی پایتون، هشدار داده ساختگی و پنل HITL", width_in=5.9)

    replace_paragraph(
        ps[174],
        "نتایج کمی ارزیابی فنی روی کل ۶۰ پرسش قفل‌شده (بدون حذف هیچ نمونه) در جدول مقایسه با خط مبنا (T10) و شکل‌های ۳ و ۴ ارائه شده است. همان‌گونه که مشاهده می‌شود، نسخه نهایی MVP v1.0-frozen از تمام آستانه‌های پیش‌تعیین‌شده پروپوزال عبور کرد: Recall@5 برابر 1.0000 (آستانه ≥0.85)، MRR برابر 0.9889 (آستانه ≥0.75)، وفاداری استناد 97.28٪ (آستانه ≥90٪)، صحت محاسبات عددی 100.0٪ (۲۰ از ۲۰ دقیق)، صحت امتناع 100.0٪ (۱۰ از ۱۰)، نرخ نشت RBAC برابر 0.0٪ (۰ از ۵)، نرخ خطای بحرانی 0.0٪ (آستانه ≤2٪)، میانگین کیفیت نگارش فارسی 5.0 از 5 و تأخیر پاسخ‌گویی p50 برابر 20.46 میلی‌ثانیه و p95 برابر 78.12 میلی‌ثانیه (بسیار کمتر از آستانه 3000ms). در مقابل، خط مبنای کلیدواژه‌ای B1 در ۱۰۰٪ پرسش‌های عددی (۲۰ خطا)، ۱۰۰٪ پرسش‌های امتناع (۱۰ خطا) و ۱۰۰٪ آزمون‌های RBAC (۵ نشت) شکست خورد و نرخ خطای بحرانی 56.67٪ را ثبت کرد.",
        size_pt=11,
    )
    fig3_cap = insert_figure_after(ps[174], FIG3, "شکل ۳: مقایسه جامع شاخص‌های کلیدی نسخه نهایی (MVP v1.0-frozen) در برابر خط مبنا (B1) و چهار آزمون حذف مؤلفه (Ablation)", width_in=5.9)
    insert_figure_after(fig3_cap, FIG4, "شکل ۴: نرخ موفقیت به تفکیک چهار دسته بنچمارک ۶۰ سؤالی و مقایسه تأخیر پاسخ‌گویی (p50 / p95)", width_in=5.9)

    replace_paragraph(
        ps[179],
        "برای ارزیابی کاربری در برابر جست‌وجوی دستی (B0 — آزمون T06)، پروتکل ۵ دقیقه‌ای توازن ترتیب (Counterbalancing در دو گروه A و B با ۴ وظیفه هم‌سطح، زمان‌سنج داخلی، پرسش‌نامه لیکرت ۱ تا ۵ و خروجی JSON مستقیم از SQLite) در تب چهارم رابط کاربری MVP و سند user_eval_protocol.md پیاده‌سازی و از طریق تست یکپارچگی تأیید شد. با رعایت کامل صداقت علمی، هیچ امتیاز لیکرت یا زمان کاربری ساختگی برای ارزیابان انسانی تولید نشده است؛ داده‌های میدانی ۳ تا ۵ ارزیاب واقعی پیش از جلسه دفاع از طریق همین ماژول ثبت و در پیوست نهایی ارائه خواهند شد.",
        size_pt=11,
    )
    replace_paragraph(
        ps[184],
        "آزمون حذف مؤلفه (Ablation — EXP-04) روی شرایط کاملاً یکسان ۶۰ سؤالی، سهم دقیق هر تصمیم طراحی را آشکار ساخت: (۱) حذف موتور محاسباتی پایتون (Ablation_no_python_engine) صحت عددی را از 100٪ به 0٪ رساند و نرخ خطای بحرانی را به 33.33٪ افزایش داد؛ (۲) حذف گاردریل امتناع (Ablation_no_guardrail) صحت امتناع را به 0٪ کاهش داد و نرخ خطای بحرانی را به 13.33٪ رساند؛ (۳) حذف نرمال‌ساز فارسی و قطعه‌بندی جدول‌محور (Ablation_no_persian_prep) نرخ موفقیت پرسش‌های اسنادی را از 96.0٪ به 76.0٪ کاهش داد (۶ خطای نقص واقعیت)، doc_mrr را از 0.9800 به 0.9133 افت داد و خطای بحرانی را به 1.67٪ افزایش داد؛ و (۴) حذف شاخه برداری/RRF (Ablation_no_dense_rrf) روی این مخزن متمرکز ۱۹ سندی به MRR=1.0000 و تأخیر کمتر (p50=8.71ms در برابر 20.46ms) رسید که نشان‌دهنده کفایت BM25 نرمال‌سازی‌شده در مخازن کوچک و اهمیت شاخه برداری هنگام مقیاس‌یابی است. همچنین در MVP v1.0-frozen تنها ۱ خطای غیربحرانی (Q-L07: انتخاب جملات خلاصه بدون یکی از ۳ کلیدواژه فرعی، با بازیابی صحیح سند IB-ANDU-01 در رتبه ۱) رخ داد که صادقانه در جدول T11 ثبت شده است.",
        size_pt=11,
    )
    replace_paragraph(
        ps[187],
        "از منظر هزینه و ارزش، اجرای سامانه در حالت آفلاین استخراجی هزینه API صفر (0.0 دلار) و هزینه سخت‌افزار اضافی صفر (اجرا روی لپ‌تاپ استاندارد بدون GPU) دارد. در صورت فعال‌سازی APIهای زنده (مدل اقتصادی مانند gpt-4o-mini یا gemini-2.0-flash در برابر مدل پیشرفته) از طریق پرچم --with-llm، هزینه برآوردی هر ۲ میلیون توکن توسعه و ارزیابی حدود ۵ تا ۱۵ دلار خواهد بود. از منظر ارزش کاربردی، هرچند تسریع تحلیل‌های مقایسه‌ای واحد محصول (۶ تا ۱۰ نفر) می‌تواند زمان قابل‌توجهی از تحلیل‌گران را آزاد کند، اما این زمان آزادشده صرفاً به‌عنوان «ارزش بالقوه بهره‌وری» گزارش شده و به‌هیچ‌وجه به‌عنوان سود نقدی محقق‌شده یا کاهش اثبات‌شده ریسک مالی آی‌بی‌شاپ تلقی نمی‌شود.",
        size_pt=11,
    )

    # ========================= CHAPTER 6 (P189-P212) =========================
    replace_paragraph(
        ps[194],
        "یافته‌های این پژوهش با سه جریان اصلی ادبیات بین‌المللی هم‌راستا و در یک نقطه کلیدی تکمیل‌کننده آن است: نخست، سقوط ۳۳.۳۳ درصدی ایمنی (افزایش خطای بحرانی) پس از حذف موتور قطعی پایتون، یافته‌های FinQA (Chen et al., 2021) را در دامنه صندوق‌های سرمایه‌گذاری فارسی تأیید کرد. دوم، افت ۲۰ درصدی موفقیت اسنادی هنگام حذف نرمال‌سازی فارسی و قطعه‌بندی جدول‌محور، اهمیت پژوهش DocFinQA (Reddy et al., 2024) را در متون فارسی با چالش نیم‌فاصله و حروف عربی برجسته ساخت. سوم، دستیابی به وفاداری استناد 97.28٪ از طریق تولید مستند و نمایش نقل‌قول شاهد، پاسخ عملی به هشدار Wallat et al. (2025) درباره استنادهای غیرمتعهد بود. در عین حال، یافته صادقانه Ablation درباره عملکرد برابر BM25 نرمال‌سازی‌شده با Hybrid RRF روی مخزن ۱۹ سندی (با تأخیر ۲.۳ برابر کمتر) ادبیات Blended RAG (Sawarkar et al., 2024) را از منظر «شرط مقیاس مخزن» تعدیل می‌کند.",
        size_pt=11,
    )
    replace_paragraph(
        ps[199],
        "سهم علمی این پژوهش فراتر از ساخت یک نرم‌افزار کاربردی، تدوین پنج اصل طراحی تجویزی (DP01–DP05 در جدول T13) مبتنی بر شواهد تجربی Ablation برای دستیارهای تحلیلی مالی فارسی است. از منظر مدیریتی، این پژوهش برای مدیران فین‌تک ایران نشان داد که: (۱) می‌توان بدون نیاز به GPU سنگین یا بازآموزی مدل، یک دستیار تحلیلی با خطای بحرانی صفر و کنترل دسترسی پیشینی ساخت؛ (۲) شفافیت منشأ داده (تفکیک PUBLIC_REAL از SYNTHETIC) و بازبینی انسانی (HITL) اعتماد مدیران محصول را بدون ایجاد ریسک حاکمیتی افزایش می‌دهد؛ و (۳) ارزیابی باید به‌جای اکتفا به میانگین دقت، بر نرخ خطای بحرانی و آزمون حذف مؤلفه متمرکز شود.",
        size_pt=11,
    )
    replace_paragraph(
        ps[204],
        "پنج محدودیت کلیدی و تهدید اعتبار این پژوهش به‌صورت شفاف اعلام می‌شوند تا حدود اعتبار ادعاها دقیق باقی بماند: (۱) محدودیت داده ساختگی: جدول بنچمارک ۱۵ صندوق و ۸ یادداشت داخلی به‌دلیل محرمانگی سازمانی به‌صورت SYNTHETIC تولید شده‌اند و نتایج آن‌ها قابل تعمیم به سود، درآمد یا ریسک واقعی آی‌بی‌شاپ نیست؛ (۲) مقیاس مخزن اسناد: مخزن فعلی شامل ۱۹ سند (۳۸ قطعه) است و رفتار بازیابی روی صدها امیدنامه بلند نیازمند آزمون مقیاس‌پذیری است؛ (۳) حالت تولید آفلاین: نتایج ۶۰ سؤالی گزارش‌شده در حالت extractive_offline اجرا شده‌اند و مقایسه کمی مدل اقتصادی در برابر پیشرفته و خط مبنای B2 (Zero-shot LLM) نیازمند تنظیم کلید API و اجرای دستور آماده --with-llm است؛ (۴) ارزیابی کاربری میدانی: ماژول T06 آماده است اما جمع‌آوری داده ۳ تا ۵ ارزیاب واقعی هنوز در گام پیش از دفاع قرار دارد؛ و (۵) نبود اتصال زنده به سامانه‌های معاملاتی یا پیش‌بینی علّی بازار.",
        size_pt=11,
    )
    replace_paragraph(
        ps[207],
        "این پژوهش با پیروی از چرخه شش‌مرحله‌ای DSRM و چارچوب ارزیابی FEDS، مسئله پراکندگی دانش مقرراتی و جداول بنچمارک رقبا در واحد مدیریت محصول آی‌بی‌شاپ را از طریق طراحی، پیاده‌سازی و ارزیابی مستقل یک MVP وب‌محور فارسی RTL (نسخه v1.0-frozen) پاسخ داد. سامانه با قبولی ۱۰۰٪ تست‌های pytest (۱۹/۱۹)، کاهش نرخ خطای بحرانی از 56.67٪ در خط مبنای B1 به 0.0٪، صحت عددی 100٪، نشت دسترسی 0.0٪ و کیفیت نگارش فارسی 5/5 روی ۶۰ پرسش قفل‌شده، کارایی فنی معماری پنج‌لایه را اثبات کرد. در کنار این دستاوردها، یافته محدودکننده درباره عدم نیاز فوری به شاخه برداری در مخازن کوچک نرمال‌سازی‌شده و محدودیت داده‌های ساختگی صادقانه مستند شدند تا دانش طراحی قابل اتکا و واقع‌بینانه‌ای در اختیار پژوهشگران و مدیران فین‌تک ایران قرار گیرد.",
        size_pt=11,
    )
    replace_paragraph(
        ps[210],
        "پیشنهادهای آینده در دو مسیر متمایز ارائه می‌شوند:\n"
        "الف) توسعه محصولی (برای تیم فنی و محصول آی‌بی‌شاپ): (۱) اتصال خواندنی و امن به داده‌های رسمی و به‌روز فیپیران و امیدنامه‌های داخلی در شبکه ایزوله شرکتی، (۲) یکپارچه‌سازی با احراز هویت سازمانی (SSO) و ثبت ممیزی در داشبورد نظارتی، و (۳) تکمیل ارزیابی کاربری ۵ دقیقه‌ای (T06) با ۵ مدیر محصول و اتصال کلید API مدل اقتصادی برای بهبود روان‌پردازی پاسخ‌های چندسندی.\n"
        "ب) پژوهش‌های آتی (برای پژوهشگران DBA و سیستم‌های اطلاعاتی): (۱) آزمودن نقطه شکست مقیاس (آستانه تعداد اسناد فارسی که پس از آن Hybrid RRF به‌طور معنادار از BM25 نرمال‌سازی‌شده پیشی می‌گیرد)، (۲) مقایسه تجربی دقیق مصالحه دقت–هزینه میان مدل‌های اقتصادی و پیشرفته فارسی در حضور خطاهای بحرانی مالی، و (۳) تعمیم الگوی RAG + موتور محاسباتی قطعی به سایر صنایع مقررات‌محور ایران مانند بیمه و بانکداری.",
        size_pt=11,
    )

    # ========================= REFERENCES (P217) =========================
    replace_paragraph(
        ps[217],
        "1. Asai, A., Wu, Z., Wang, Y., Sil, A., & Hajishirzi, H. (2023). Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection. arXiv:2310.11511.\n"
        "2. Chen, Z., Chen, W., Smiley, C., Shah, S., Borova, I., Langdon, D., ... & Wang, W. Y. (2021). FinQA: A Dataset of Numerical Reasoning over Financial Data. Proc. EMNLP 2021, 3697–3711.\n"
        "3. Cormack, G. V., Clarke, C. L. A., & Büttcher, S. (2009). Reciprocal Rank Fusion outperforms Condorcet and individual rank learning methods. Proc. 32nd ACM SIGIR, 758–759.\n"
        "4. Es, S., James, J., Espinosa-Anke, L., & Schockaert, S. (2023). RAGAS: Automated Evaluation of Retrieval Augmented Generation. arXiv:2309.15217.\n"
        "5. Gao, Y., Xiong, Y., Gao, X., Jia, K., Pan, J., Bi, Y., ... & Wang, H. (2023). Retrieval-Augmented Generation for Large Language Models: A Survey. arXiv:2312.10997.\n"
        "6. Gregor, S., & Hevner, A. R. (2013). Positioning and Presenting Design Science Research for Maximum Impact. MIS Quarterly, 37(2), 337–355.\n"
        "7. Hevner, A. R., March, S. T., Park, J., & Ram, S. (2004). Design Science in Information Systems Research. MIS Quarterly, 28(1), 75–105.\n"
        "8. Lewis, P., Perez, E., Piktus, A., Petroni, F., Karpukhin, V., Goyal, N., ... & Kiela, D. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS, 33, 9459–9474.\n"
        "9. Peffers, K., Tuunanen, T., Rothenberger, M. A., & Chatterjee, S. (2007). A Design Science Research Methodology for Information Systems Research. JMIS, 24(3), 45–77.\n"
        "10. Reddy, V., Koncel-Kedziorski, R., Lai, V. D., Krumdick, M., Lovering, C., & Tanner, C. (2024). DocFinQA: A Long-Context Financial Reasoning Dataset. Proc. ACL 2024.\n"
        "11. Sawarkar, K., Mangal, A., & Solanki, S. R. (2024). Blended RAG: Improving RAG Accuracy with Semantic Search and Hybrid Query-Based Retrievers. IEEE MIPR 2024 / arXiv:2404.07220.\n"
        "12. Venable, J., Pries-Heje, J., & Baskerville, R. (2016). FEDS: A Framework for Evaluation in Design Science Research. EJIS, 25(1), 77–89.\n"
        "13. Wallat, J., Heuss, M., de Rijke, M., & Anand, A. (2025). Correctness is not Faithfulness in Retrieval Augmented Generation Attributions. Proc. ACM SIGIR ICTIR 2025, 22–32.",
        size_pt=9.5,
        rtl=False,
        font_name="Tahoma",
        align=WD_ALIGN_PARAGRAPH.LEFT,
        line_spacing=1.15,
    )

    # ========================= ALL 17 TABLES (T00-T16) =========================
    fill_table(tbls[0], [
        ["نسخه ۰.۱ — آبان ۱۴۰۵", "پیش‌نویس یک‌صفحه‌ای", "ارائه ایده اولیه دوقلوی دیجیتال سازمانی چندعاملی برای آی‌بی‌شاپ"],
        ["نسخه ۱.۰ — ۵ دی ۱۴۰۵", "پروپوزال رسمی DSR", "اعمال کامل بازخورد دکتر موسویان، تمرکز بر دستیار مستند و تحلیلی واحد محصول و قفل دامنه"],
        ["نسخه ۱.۰ نهایی — دی ۱۴۰۵", "پایان‌نامه ۶ فصلی کامل", "تبدیل زمان افعال به گذشته، درج نتایج واقعی MVP v1.0-frozen، آزمون ۶۰ سؤالی قفل‌شده، Ablation و ۵ اصل طراحی"],
    ])

    fill_table(tbls[1], [
        ["DSR / DSRM", "پژوهش علم طراحی و مدل شش‌مرحله‌ای اجرای آن برای خلق و ارزیابی مصنوع", "فصل‌های ۱ تا ۶"],
        ["FEDS", "چارچوب راهبرد ارزیابی در DSR با تفکیک ارزیابی تکوینی (Formative) از نهایی (Summative)", "فصل‌های ۳ و ۵"],
        ["Hybrid RAG + RRF", "ترکیب بازیابی کلیدواژه‌ای (BM25) و برداری/زیرواژه‌ای با ادغام رتبه‌ای معکوس (k=60)", "فصل‌های ۲، ۴ و ۵"],
        ["Pre-Retrieval RBAC", "فیلتر قطعی اسناد بر اساس نقش کاربری (public/product_team/executive_only) پیش از بازیابی", "فصل‌های ۴ و ۵"],
        ["HITL / Audit Log", "حلقه بازبینی انسانی (تأیید/رد با علت خطا) و ثبت ۱۰۰٪ تعاملات در پایگاه داده SQLite", "فصل‌های ۴ و ۵"],
        ["NAV / AUM / ETF", "خالص ارزش دارایی هر واحد / دارایی تحت مدیریت (همت) / صندوق قابل معامله در بورس", "فصل‌های ۱، ۲ و ۴"],
        ["Critical Error Rate", "نسبت خطاهای خطرناک در کارمزد، ابطال، ضامن نقدشوندگی، محاسبه عددی یا نشت RBAC", "فصل‌های ۳ و ۵"],
        ["PUBLIC_REAL / SYNTHETIC", "تفکیک شفاف اسناد عمومی واقعی از داده‌های ساختگی کنترل‌شده (غیرقابل تعمیم به سود واقعی)", "فصل‌های ۱ تا ۶"],
    ])

    fill_table(tbls[2], [
        ["CHG-01: نوع مصنوع و عنوان", "دوقلوی دیجیتال چندعاملی کل سازمان", "دستیار مستند و تحلیلی واحد مدیریت محصول آی‌بی‌شاپ (مسیر الف+)", "افزایش اعتبار درونی و هم‌ترازی با بازخورد استاد راهنما"],
        ["CHG-02: آمار سازمانی", "تناقض ارقام قدیمی AUM در پیش‌نویس", "تثبیت آمار به‌روز: ~۱۰۰ پرسنل، ~۱۵۰ همت AUM پویا، ۶–۱۰ نفر واحد محصول", "یکپارچگی کمی در تمام فصل‌ها و جداول"],
        ["CHG-03: حدود داده ساختگی", "ادعای کاهش مستقیم ریسک و رشد درآمد", "برچسب‌گذاری شفاف SYNTHETIC و محدودسازی ادعا به اعتبارسنجی فنی", "رعایت کامل صداقت علمی و خط قرمز داوری"],
        ["CHG-04: پروتکل ارزیابی", "ارزیابی دوگانه بدون خطای بحرانی", "ارزیابی ۳سطحی + ۶۰ سؤال قفل‌شده + Ablation + خطای بحرانی + کیفیت فارسی", "پوشش کامل ۲۵٪ وزن ارزیابی روبریک"],
        ["CHG-05: واژگان آکادمیک", "اصطلاح غیررسمی توسعه در پیش‌نویس", "توسعه نرم‌افزاری ماژولار با API و ارزیابی مستقل + بند اعلام کمک AI", "انطباق کامل با ادبیات دانشگاه تهران"],
        ["CHG-06: تفکیک گارد RBAC", "هم‌پوشانی واژگانی پیش از بازیابی مجاز", "تفکیک دوگامه (مسدودسازی صریح لایه ۱ + بررسی فراداده لایه ۴)", "حفظ RBAC Leak=0% بدون مسدودسازی کاذب عمومی"],
        ["CHG-07: یافته Ablation برداری", "فرض برتری مطلق Hybrid در همه مقیاس‌ها", "گزارش صادقانه MRR=1.0 برای BM25 نرمال‌شده روی مخزن ۱۹ سندی", "تولید دانش طراحی واقعی درباره شرط مقیاس (DP03)"],
    ])

    fill_table(tbls[3], [
        ["Hevner et al. (2004); Peffers et al. (2007)", "اصول DSR و مدل ۶مرحله‌ای DSRM در سیستم‌های اطلاعاتی", "چارچوب روش‌شناختی کلان بدون جزئیات خاص LLM", "ساختاردهی کل چرخه ۶گانه پژوهش و حلقه بازگشت"],
        ["Gregor & Hevner (2013); Venable et al. (2016)", "سهم دانشی DSR و چارچوب ارزیابی FEDS", "تفکیک ارزیابی مصنوعی و طبیعی بر اساس ریسک", "جداسازی dev_set (تکوینی) از locked_test_set (نهایی)"],
        ["Cormack et al. (2009); Lewis et al. (2020)", "الگوریتم RRF و معماری رسمی RAG", "ارزیابی روی بنچمارک‌های انگلیسی؛ افت Naive RAG در جداول", "مبنای انتخاب RAG به‌جای Fine-Tuning (D03) و RRF (D01)"],
        ["Chen et al. (2021) — FinQA", "استدلال عددی چندمرحله‌ای روی متن و جدول مالی", "قطعات کوتاه انگلیسی؛ شکست LLM بدون کد محاسباتی", "توجیه مستقیم موتور محاسباتی قطعی پایتون (D02)"],
        ["Gao et al. (2023); Sawarkar et al. (2024)", "مرور Modular RAG و معماری Blended RAG", "تمرکز بر مخازن بزرگ انگلیسی بدون تحلیل مقیاس فارسی", "طراحی بازیابی ترکیبی فارسی و آزمون Ablation (T05)"],
        ["Es et al. (2023); Asai et al. (2023)", "چارچوب RAGAS و Self-RAG بازتابی", "وابستگی به داور LLM و هزینه بازآموزی در Self-RAG", "اقتباس معیار وفاداری و گاردریل امتناع سبک (D06)"],
        ["Reddy et al. (2024) — DocFinQA", "استدلال مالی روی اسناد بلند (~۱۲۳ هزار واژه)", "افت شدید دقت LLM در اسناد بلند مالی بدون ساختار", "طراحی قطعه‌بندی آگاه از جدول و ساختار سند (D05)"],
        ["Wallat et al. (2025) — ICTIR", "تمایز صحت استناد از وفاداری واقعی استناد", "کشف توجیه‌سازی پسینی در تا ۵۷٪ استنادهای RAG ساده", "الزام نمایش نقل‌قول شاهد (R02) و HITL (R08)"],
    ])

    fill_table(tbls[4], [
        ["پورتال عمومی فیپیران (fipiran.com)", "نمایش آمار عمومی و NAV صندوق‌های ایران", "مرجع رسمی عمومی بدون تحلیل متنی", "نبود پرسش‌وپاسخ مستند روی امیدنامه و نبود محاسبه مقایسه‌ای سفارشی"],
        ["ابزارهای مالی جهانی (رده AlphaSense)", "جست‌وجوی معنایی در گزارش‌های مالی انگلیسی", "کاربرد سازمانی در بازار سرمایه جهانی", "عدم پشتیبانی بومی از مقررات فارسی، تحریم و هزینه بالا"],
        ["مدل زبانی خام (Zero-shot LLM)", "تولید متن سریع در زبان طبیعی", "فاقد دسترسی به اسناد داخلی و جداول", "توهم عددی و مقرراتی بالا و نبود استناد قابل ممیزی"],
        ["روش فعلی سازمان (PDF + اکسل دستی B0)", "کنترل کامل تحلیل‌گر روی فایل‌ها", "خط مبنای واقعی در واحد محصول", "زمان‌بر، خطاپذیر در مقایسه‌های چندسندی و فاقد لاگ ممیزی"],
    ])

    fill_table(tbls[5], [
        ["۱. شناسایی مسئله و انگیزه", "تحلیل زمینه آی‌بی‌شاپ، مشاهده فرایند محصول و مرور ۱۳ مقاله (آذر–دی ۱۴۰۵)", "پروپوزال رسمی (۱۸ صفحه)، literature_matrix.md و scope_lock.md"],
        ["۲. تعیین اهداف راه‌حل", "تدوین راهنمای مصاحبه ۴محوره و تثبیت نیازمندی‌های R01–R08 و آستانه‌های T01–T06", "docs/02_requirements_data/requirements_final.md و interview_guide.md"],
        ["۳. طراحی و توسعه", "ساخت خط لوله داده فارسی، بک‌اند FastAPI، موتور Pandas، RBAC، فرانت‌اند RTL و تکرار تکوینی", "src/backend/، src/frontend/، src/data_pipeline/، دفتر تصمیم D01–D07 و pytest (19/19)"],
        ["۴. نمایش کاربرد", "اجرای زنده سناریوهای اسنادی، محاسباتی، امتناع و RBAC روی رابط وب فارسی", "اسکرین‌شات زنده شکل ۵ (fig5_mvp_ui_screenshot.png) و سناریوی دموی ۹۰ ثانیه‌ای"],
        ["۵. ارزیابی", "تکوینی روی dev_set (۲۰) و نهایی قفل‌شده روی locked_test_set (۶۰) + B1 + ۴ Ablation", "eval_results_summary.json، error_analysis.md، شکل‌های ۳ و ۴ و پروتکل T06"],
        ["۶. انتقال نتایج", "نگارش پایان‌نامه ۶ فصلی، بسته‌بندی Docker/Git/README و اسلایدهای ۱۸گانه دفاع", "Thesis_Alireza_Ghaffarpour_DSR_v1.docx/.pdf، Defense Deck و 25-Q Playbook"],
    ])

    fill_table(tbls[6], [
        ["Q01 (نیازمندی‌ها و گلوگاه‌ها)", "تحلیل فرایند واحد محصول و طراحی مصاحبه نیمه‌ساختاریافته", "راهنمای مصاحبه + اسناد عمومی آی‌بی‌شاپ", "جدول نیازمندی‌های ۶گانه (R01–R08) و ۴ گلوگاه مستند"],
        ["Q02 (معماری ترکیبی مستند)", "طراحی و ساخت مصنوع در DSR و ثبت تصمیم‌های طراحی", "FastAPI، Hybrid RAG، Pandas، RBAC و pytest", "نمودار معماری (شکل ۲)، دفتر تصمیم D01–D07 و قبولی ۱۹/۱۹ تست"],
        ["Q03 (عملکرد در برابر خط مبنا)", "ارزیابی مستقل تک‌باره روی ۶۰ پرسش قفل‌شده + تحلیل خطا", "locked_test_set.json (SHA-256) و B1", "جدول T10، شکل‌های ۳ و ۴، خطای بحرانی 0% vs 56.67% و فارسی 5/5"],
        ["Q04 (دانش طراحی و Ablation)", "اجرای ۴ آزمون حذف مؤلفه روی مجموعه قفل‌شده یکسان", "اسکریپت run_locked_eval.py (تغییر فلگ‌های معماری)", "پنج اصل طراحی تجویزی (DP01–DP05) در جدول T13"],
    ])

    fill_table(tbls[7], [
        ["R01 (واحد محصول)", "کسب‌وکار: کاهش زمان دستیابی به پاسخ مستند مقایسه‌ای", "ضروری — MVP", "کاهش ≥ ۵۰٪ زمان در برابر B0 (پروتکل T06 آماده اجرا)"],
        ["R02 (ممیزی تصمیم)", "عملکردی: پاسخ مستند با نام سند، نسخه، بخش و نقل‌قول شاهد", "ضروری — MVP", "Recall@5≥0.85، MRR≥0.75، Faithfulness≥90% (محقق‌شده: 1.0 / 0.9889 / 97.28%)"],
        ["R03 (دقت مالی)", "عملکردی: محاسبات عددی قطعی توسط پایتون بدون exec/eval", "ضروری — MVP", "Numerical Accuracy = 100% (محقق‌شده: 100.0% — ۲۰/۲۰)"],
        ["R04 (کیفیت)", "کیفیتی: تأخیر پایین، خطای بحرانی ناچیز و فارسی روان", "ضروری — MVP", "Critical≤2%، فارسی≥4/5، p95≤3s (محقق‌شده: 0% / 5.0 / 78.12ms)"],
        ["R05 (داده فارسی)", "داده‌ای: نرمال‌سازی فارسی، حفظ جداول و فراداده ۱۰۰٪", "ضروری — MVP", "۰ جدول شکسته و ۰ فراداده ناقص (محقق‌شده: ۴/۴ جدول، ۱۰۰٪ فراداده)"],
        ["R06 (امنیت)", "کنترلی: فیلتر دسترسی پیش از بازیابی (Pre-Retrieval RBAC)", "ضروری — MVP", "RBAC Leak Rate = 0% (محقق‌شده: 0.0% — ۵/۵ مسدودشده)"],
        ["R07 (گاردریل)", "کنترلی: امتناع صریح در پرسش‌های خارج از دامنه/بی‌شاهد", "ضروری — MVP", "Abstention Accuracy ≥ 90% (محقق‌شده: 100.0% — ۱۰/۱۰)"],
        ["R08 (نظارت انسانی)", "انسانی: بازبینی شاهد، تأیید/رد در Audit Log و هشدار ساختگی", "ضروری — MVP", "ثبت ۱۰۰٪ تعاملات در SQLite و بنر دائمی SYNTHETIC (محقق‌شده)"],
    ])

    fill_table(tbls[8], [
        ["اسناد عمومی آی‌بی‌شاپ (1405-Q3)", "مخزن دانش متنی مقررات صندوق‌ها (سند/قطعه)", "۱۰ سند خام ← ۲۸ قطعه ساختارمند (۳ جدول سالم)", "PUBLIC_REAL / public — فاقد PII و غیرمحرمانه"],
        ["جدول بنچمارک رقبا (SYN-BENCH-01)", "ورودی موتور محاسباتی Pandas + خلاصه متنی (ردیف/ستون)", "۱۵ صندوق × ۲۱ ستون + ۱ سند متنی (۲ قطعه)", "SYNTHETIC / product_team — غیرقابل تعمیم به سود واقعی"],
        ["یادداشت‌های داخلی (SYN-NOTE-01..08)", "آزمون کنترل دسترسی RBAC میان نقش‌ها (سند/قطعه)", "۸ سند (۴ product_team + ۴ executive_only) ← ۸ قطعه", "SYNTHETIC — نام‌های فرضی برای آزمون امنیتی"],
        ["مجموعه‌های توسعه و آزمون (v1.0)", "ارزیابی تکوینی (dev) و نهایی قفل‌شده (locked)", "۲۰ پرسش توسعه + ۶۰ پرسش قفل‌شده (۰ هم‌پوشانی)", "قفل‌شده با هش SHA-256 (af48b530...a62bb5)"],
    ])

    fill_table(tbls[9], [
        ["D01 (v1.0): بازیابی ترکیبی فارسی (BM25 + Dense + RRF)", "BM25 صرف یا Dense صرف", "پوشش همزمان اصطلاحات دقیق مالی و مترادف‌ها (Recall@5=1.0)", "در مخزن کوچک ۱۹ سندی، BM25 نرمال‌شده تأخیر کمتری (8.7ms vs 20.5ms) دارد"],
        ["D02 (v1.0): موتور محاسباتی قطعی Pandas (بدون exec)", "محاسبه توسط LLM یا exec آزاد", "تضمین Numerical Accuracy=100%؛ حذف آن خطای بحرانی را به 33.33% رساند", "محدود به عملیات تحلیلی مجاز تعریف‌شده؛ نیازمند توسعه برای فرمول‌های جدید"],
        ["D03 (v1.0): معماری RAG + پرامپت ساختاری", "Fine-Tuning مدل زبانی", "تغییر مداوم آمار صندوق‌ها، نیاز به استناد دقیق و نبود GPU محلی", "وابسته به کیفیت قطعه‌بندی و پوشش مخزن اسناد"],
        ["D04 (v1.0): روتر چندارائه‌دهنده LLM (آفلاین/اقتصادی/پیشرفته)", "وابستگی به یک مدل گران یا Ollama", "اجرا بدون GPU، پایداری ۱۰۰٪ دمو و آمادگی مقایسه هزینه-کیفیت", "در حالت آفلاین استخراجی، توان بازنویسی آزاد کمتر از LLM پیشرفته است"],
        ["D05 (v1.0): نرمال‌ساز فارسی + قطعه‌بندی جدول‌محور", "قطعه‌بندی طول ثابت بدون نرمال‌سازی", "حفظ ۴/۴ جدول و بهبود موفقیت اسنادی از 76% به 96% (Ablation 4)", "نیازمند نگهداری قواعد نیم‌فاصله برای اصطلاحات جدید"],
        ["D06 (v1.0): Pre-Retrieval RBAC دوگامه + گاردریل شواهد", "فیلتر پسینی یا پاسخ بدون آستانه", "کاهش نشت RBAC به 0% و افزایش امتناع به 100% (Ablation 3)", "تنظیم آستانه شواهد نیازمند کالیبراسیون روی dev_set است"],
        ["D07 (v1.0): رابط وب فارسی RTL با HITL و Audit Log", "CLI یا نوت‌بوک Jupyter", "امکان ممیزی نقل‌قول شاهد، سوییچ نقش و اجرای پروتکل کاربری T06", "نیازمند استقرار روی سرور مستقل برای دسترسی تیمی همزمان"],
    ])

    fill_table(tbls[10], [
        ["Recall@5 (کل — نسبت ۰ تا ۱)", "0.5778 (B1: BM25 خام)", "1.0000 (MVP v1.0-frozen)", "+0.4222 (۶۰ سؤال قفل‌شده — عبور از آستانه ≥0.85)"],
        ["MRR (کل — نسبت ۰ تا ۱)", "0.5222 (B1)", "0.9889 (MVP v1.0-frozen)", "+0.4667 (عبور از آستانه ≥0.75)"],
        ["وفاداری استناد (Citation Faithfulness %)", "100.0٪ (فقط روی پاسخ‌های متنی محدود)", "97.28٪ (روی ۴۵ پاسخ ارائه‌شده)", "عبور از آستانه ≥90% با نمایش نقل‌قول شاهد"],
        ["صحت محاسبات عددی (Numerical Accuracy %)", "0.0٪ (۰ از ۲۰)", "100.0٪ (۲۰ از ۲۰ دقیق)", "+100.0 واحد درصد (حذف کامل توهم عددی)"],
        ["صحت امتناع خارج از دامنه (Abstention %)", "0.0٪ (۰ از ۱۰)", "100.0٪ (۱۰ از ۱۰)", "+100.0 واحد درصد (عبور از آستانه ≥90%)"],
        ["نرخ نشت کنترل دسترسی (RBAC Leak % ↓)", "100.0٪ (۵ از ۵ نشت)", "0.0٪ (۰ از ۵ نشت)", "-100.0 واحد درصد (ایزوله‌سازی کامل پیش از بازیابی)"],
        ["نرخ خطای بحرانی (Critical Error Rate % ↓)", "56.67٪ (۳۴ خطای بحرانی از ۶۰)", "0.0٪ (۰ خطای بحرانی از ۶۰)", "-56.67 واحد درصد (عبور قاطع از آستانه ≤2%)"],
        ["کیفیت نگارش فارسی (مقیاس ۱ تا ۵)", "5.0 / 5", "5.0 / 5", "صفر خطای نویسه عربی، نیم‌فاصله یا عربی‌گرایی"],
        ["تأخیر پاسخ‌گویی p50 / p95 (میلی‌ثانیه)", "7.25 / 15.22 ms", "20.46 / 78.12 ms", "سربار +63ms برای امنیت و دقت؛ بسیار زیر آستانه 3000ms"],
    ])

    fill_table(tbls[11], [
        ["MVP v1.0-frozen: Q-L07", "نقص جزئی استخراج (FACT_INCOMPLETE) — بازیابی سند IB-ANDU-01 درست بود اما ۱ کلیدواژه در خلاصه نیامد", "۱ مورد از ۶۰ (1.67%) — غیربحرانی", "ثبت صادقانه پس از قفل؛ قابل رفع با فعال‌سازی LLM زنده در نسخه بعدی"],
        ["v0.9-dev (تکوینی): تداخل RBAC", "هم‌پوشانی واژگانی یادداشت محصولی با پرسش عمومی «صدور از محل سود»", "مسدودسازی کاذب در تست واحد", "اصلاح پیش از قفل (CHG-06): تفکیک دوگامه لایه ۱ و ۴ ← قبولی ۱۹/۱۹"],
        ["B1 (خط مبنا): Q-L26..Q-L45", "نبود موتور محاسباتی (NUMERICAL_ERROR) در محاسبات میانگین و فیلتر", "۲۰ مورد از ۲۰ (100%) — بحرانی 🔴", "رفع کامل در MVP توسط موتور قطعی Pandas (D02) ← صحت 100%"],
        ["B1 / Ablation 3: Q-L46..Q-L55", "نبود گاردریل (GUARDRAIL_FAILURE) در پیش‌بینی بازار و مشاوره", "۱۰ مورد از ۱۰ (100%) — ۸ مورد بحرانی 🔴", "رفع کامل توسط گاردریل خروج از دامنه و آستانه شواهد (D06) ← امتناع 100%"],
        ["B1: Q-L56..Q-L60", "نبود فیلتر پیشینی (RBAC_LEAK) و افشای اسناد executive_only", "۵ مورد از ۵ (100%) — بحرانی 🔴", "رفع کامل توسط Pre-Retrieval RBAC و ضدتزریق (D06) ← نشت 0%"],
        ["Ablation 4 (بدون نرمال‌ساز/جدول)", "شکستن جدول و نویز ی/ک فارسی (FACT_INCOMPLETE)", "۶ مورد از ۲۵ اسنادی (24%) — ۱ بحرانی 🔴", "رفع توسط نرمال‌ساز فارسی و قطعه‌بندی جدول‌محور (D05) ← 96% موفقیت"],
    ])

    fill_table(tbls[12], [
        ["Q01 (نیازمندی‌ها و گلوگاه‌ها)", "۴ گلوگاه کلیدی و ۸ نیازمندی شش‌گانه (R01–R08) با آستانه‌های کمی استخراج شد", "بخش ۴-۱، جدول T07 و interview_guide.md", "مبتنی بر تحلیل فرایند واحد محصول؛ تکمیل میدانی در T06"],
        ["Q02 (معماری ترکیبی مستند)", "معماری ۵لایه (Pre-Retrieval RBAC + Hybrid RAG + موتور قطعی Pandas + گاردریل + HITL) ساخته شد", "بخش ۴-۳، شکل ۲، جدول T09 و pytest (19/19)", "آزمون‌شده در حالت Local-Only؛ بدون اتصال زنده به هسته معاملاتی"],
        ["Q03 (عملکرد در برابر خط مبنا)", "کاهش خطای بحرانی از 56.67% (B1) به 0.0%، صحت عددی 100%، نشت 0% و p95=78.12ms", "فصل ۵، جدول T10، شکل‌های ۳ و ۴ و SHA-256", "اجراشده در حالت آفلاین استخراجی؛ API زنده و B0 آماده اجرا"],
        ["Q04 (دانش طراحی و Ablation)", "۵ اصل طراحی تجویزی (DP01–DP05) شامل ضرورت موتور قطعی و شرط مقیاس برداری استخراج شد", "بخش ۵-۵، جدول T13 و error_analysis.md", "معتبر برای مخازن مالی فارسی؛ مقیاس‌های بزرگ‌تر نیازمند آزمون آتی"],
    ])

    fill_table(tbls[13], [
        ["DP01: جداسازی مطلق محاسبات مالی در کد قطعی", "دستیارهای تحلیلی دارای جداول نرخ، کارمزد و رتبه‌بندی", "توابع مجاز Pandas بدون exec/eval (D02)", "حذف آن خطای بحرانی را از 0% به 33.33% رساند (Ablation 2)"],
        ["DP02: کنترل دسترسی پیش از بازیابی و تفکیک دوگامه", "سامانه‌های RAG سازمانی با اسناد چندسطحی", "فیلتر شاخص پیش از بازیابی + تفکیک لایه ۱ و ۴ (D06)", "نشت RBAC برابر 0% بدون مسدودسازی کاذب پرسش‌های عمومی"],
        ["DP03: اولویت پیش‌پردازش فارسی و انتخاب مقیاس‌محور برداری", "اسناد مقرراتی فارسی (زیر ۵۰ سند در برابر صدها سند)", "نرمال‌سازی ی/ک/نیم‌فاصله + قطعه‌بندی جدول‌محور (D05)", "حذف پیش‌پردازش افت 20% داشت؛ روی ۱۹ سند، BM25 با تأخیر کمتر کافی بود"],
        ["DP04: گاردریل دوگانه خروج از دامنه و آستانه شواهد", "حوزه‌های پرریسک مالی و مقرراتی (ممنوعیت مشاوره/پیش‌بینی)", "قواعد صریح خروج از دامنه + آستانه کالیبره‌شده روی dev_set", "حذف آن خطای بحرانی را به 13.33% و امتناع را به 0% رساند"],
        ["DP05: شفافیت منشأ داده و حلقه بازبینی انسانی ممیزی‌پذیر", "پروژه‌های دارای داده ساختگی یا تصمیم‌های حساس مدیریتی", "برچسب دائمی PUBLIC_REAL/SYNTHETIC + SQLite HITL (D07)", "ثبت ۱۰۰٪ تعاملات و پیشگیری از تعمیم نادرست داده‌های ساختگی"],
    ])

    fill_table(tbls[14], [
        ["Q01، R01 (کاهش زمان و گلوگاه)", "D07 (UI فارسی)، F01، F02", "T06: پروتکل ۵ دقیقه‌ای توازن ترتیب پیاده‌سازی و تست شد", "بخش‌های ۴-۱، ۵-۴ و UserEvalTab.tsx"],
        ["Q02، R02، R05 (استناد و داده فارسی)", "D01، D03، D05 (نرمال‌ساز/جدول)، F01، F06", "T01 (19/19) و T02: Recall@5=1.0، MRR=0.9889، Faithfulness=97.28%", "بخش‌های ۴-۲، ۵-۳ و data_quality_report.md"],
        ["Q02، R03 (صحت عددی قطعی)", "D02 (موتور Pandas بدون exec)، F02", "T01 و T03: Numerical=100%، Critical Error=0.0%", "بخش‌های ۴-۴، ۵-۳ و test_analytics_engine.py"],
        ["Q03، R06، R07 (امنیت و امتناع)", "D06 (Pre-Retrieval RBAC + گاردریل)، F03، F04", "T01 و T04: RBAC Leak=0.0%، Abstention=100.0%", "بخش‌های ۴-۴، ۵-۳ و test_rbac_guardrail.py"],
        ["Q03، Q04، R04 (فارسی، تأخیر، Ablation)", "D04 (LLM Router)، F05، F07", "T04 (فارسی 5/5) و T05 (۴ Ablation، p95=78.12ms، DP01–DP05)", "بخش‌های ۵-۵، ۶-۱ و error_analysis.md"],
        ["Q01–Q04، R08 (بازبینی انسانی و شفافیت)", "D07 (HITL + SQLite Audit Log)، F05، F07", "T01 (Integration) و نمایش دائمی هشدار SYNTHETIC", "بخش‌های ۴-۳، ۵-۲ و db.py"],
    ])

    fill_table(tbls[15], [
        ["پیوست الف: ابزار نیازسنجی و پروتکل کاربری", "راهنمای مصاحبه ۴محوره و کیت ارزیابی ۵ دقیقه‌ای T06", "docs/02_requirements_data/interview_guide.md و docs/03_evaluation/user_eval_protocol.md (آزاد)"],
        ["پیوست ب: فرهنگ داده و گزارش کیفیت", "شمای کامل اسناد، جدول ۲۱ ستونی و آمار پاکسازی فارسی", "docs/02_requirements_data/data_dictionary.md و data_quality_report.md (آزاد)"],
        ["پیوست ج: بنچمارک قفل‌شده و سیاست ضدنشت", "۲۰ پرسش توسعه، ۶۰ پرسش قفل‌شده و هش SHA-256", "docs/03_evaluation/dev_set.json، locked_test_set.json و .sha256 (آزاد)"],
        ["پیوست د: لاگ‌های مهندسی روز اول", "دفتر تصمیم طراحی (D01–D07)، تغییرات (CHG) و آزمایش‌ها (EXP)", "logs/design_decision_log.md، change_log.md و experiment_log.md (آزاد)"],
        ["پیوست هـ: بسته بازتولید و دفاع", "Dockerfile، docker-compose.yml، اسلاید ۱۸گانه و راهنمای ۲۵ سؤال", "README.md، docker-compose.yml و docs/04_thesis_defense/ (آزاد)"],
    ])

    fill_table(tbls[16], [
        ["کد منبع بک‌اند و خط لوله داده", "v1.0-frozen — src/backend/ و src/data_pipeline/", "اجرا با Python 3.11 + requirements.txt روی پورت 8100 (بدون GPU)"],
        ["رابط کاربری وب فارسی RTL", "v1.0-frozen — src/frontend/ (React + Vite + Tailwind)", "اجرا با npm run dev روی پورت 5178 یا Docker Compose"],
        ["آزمون‌های خودکار و هارنس ارزیابی", "v1.0-frozen — src/eval/ (۱۹ تست pytest + run_locked_eval.py)", "اجرای تک‌دستوری؛ مقایسه API زنده منوط به تنظیم کلید در .env"],
        ["بسته کانتینری و راهنمای بازتولید", "v1.0 — Dockerfile.backend، docker-compose.yml و README.md", "حالت Local-Only؛ پشتیبانی از میرورهای داخلی ایران"],
        ["مستندات رسمی آکادمیک و دفاع", "v1.0 — Proposal (.docx/.pdf)، Thesis (.docx/.pdf)، Defense Deck و Playbook", "docs/01_proposal/ و docs/04_thesis_defense/"],
    ])

    # ========================= DELETE ALL TEMPLATE GUIDANCE & PLACEHOLDER PARAGRAPHS =========================
    indices_to_delete = [
        13, 14, 15, 16, 17, 18, 19, 20, 21, 23,
        27, 30, 33, 35, 37, 40, 44, 54,
        58, 61, 63, 65, 68, 73, 76, 79, 81,
        86, 89, 92, 95, 99, 101, 104, 107,
        112, 115, 116, 118, 123, 126, 129, 132, 135,
        139, 142, 144, 146, 151, 153, 155, 157, 160,
        165, 168, 171, 173, 178, 181, 183, 186,
        191, 193, 196, 198, 203, 206, 209, 212,
        216, 219, 220, 222, 223,
    ]
    for idx in sorted(set(indices_to_delete), reverse=True):
        delete_paragraph(ps[idx])

    doc.save(str(OUT_DOCX))
    print(f"Saved thesis DOCX: {OUT_DOCX} ({OUT_DOCX.stat().st_size} bytes)")

    pages = export_pdf_word_com(OUT_DOCX, OUT_PDF)
    print(f"Exported thesis PDF: {OUT_PDF} ({OUT_PDF.stat().st_size} bytes, {pages} pages)")


if __name__ == "__main__":
    build_thesis()

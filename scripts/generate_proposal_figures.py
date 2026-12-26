"""Generate publication-grade Persian RTL diagrams via HTML/SVG + Edge Headless (native HarfBuzz RTL)."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from PIL import Image, ImageChops

sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent.parent
OUT_DIR = BASE / "docs" / "01_proposal" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
EDGE = next((p for p in EDGE_CANDIDATES if os.path.exists(p)), None)
if not EDGE:
    raise RuntimeError("Microsoft Edge not found for headless diagram rendering.")

FIG1_HTML = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1240px;
    background: #ffffff;
    font-family: "DanaFaNum", "B Mitra", "Tahoma", sans-serif;
    color: #1f2937;
    padding: 22px 28px 20px 28px;
  }
  .subtitle-bar {
    display: flex;
    justify-content: center;
    margin-bottom: 18px;
  }
  .subtitle-pill {
    background: #f4f7fa;
    border: 1.5px solid #cbd5e1;
    border-right: 4px solid #0f2a4a;
    color: #0f2a4a;
    font-size: 14.5px;
    font-weight: 700;
    padding: 7px 20px;
    border-radius: 8px;
  }
  .canvas { position: relative; width: 1184px; height: 425px; }
  .row { display: flex; justify-content: space-between; gap: 40px; position: relative; z-index: 2; }
  .row.bottom { margin-top: 86px; }
  .card {
    flex: 1;
    border-radius: 12px;
    padding: 16px 18px;
    border: 1.8px solid;
    border-top: 5px solid;
    min-height: 142px;
    display: flex;
    flex-direction: column;
    justify-content: center;
    box-shadow: 0 4px 14px rgba(15, 42, 74, 0.07);
  }
  .card h2 { font-size: 17px; font-weight: 800; margin-bottom: 8px; line-height: 1.4; }
  .card p { font-size: 14.2px; line-height: 1.72; color: #334155; font-weight: 500; }
  .c1 { background: #f4f7fa; border-color: #cbd5e1; border-top-color: #0f2a4a; } .c1 h2 { color: #0f2a4a; }
  .c2 { background: #edf6f7; border-color: #b7d9dd; border-top-color: #116a7b; } .c2 h2 { color: #0e5866; }
  .c3 { background: #f5f3fa; border-color: #d4cae8; border-top-color: #5b3e96; } .c3 h2 { color: #4c2f85; }
  .c4 { background: #fdf8ee; border-color: #e6d3a7; border-top-color: #b4832c; } .c4 h2 { color: #8c621b; }
  .c5 { background: #fdf2f2; border-color: #e8c6c6; border-top-color: #a63a3a; } .c5 h2 { color: #8c2a2a; }
  .c6 { background: #eef8f2; border-color: #bddfc9; border-top-color: #1f7a4c; } .c6 h2 { color: #165e39; }
  .ltr {
    direction: ltr;
    unicode-bidi: embed;
    font-family: "Segoe UI", "Calibri", sans-serif;
    font-weight: 700;
    font-size: 13px;
    letter-spacing: 0.01em;
  }
  svg.arrows { position: absolute; top: 0; left: 0; width: 1184px; height: 425px; z-index: 1; pointer-events: none; }
  .feedback-badge {
    position: absolute;
    top: 164px;
    left: 330px;
    background: #ffffff;
    border: 1.6px dashed #a63a3a;
    color: #8c2a2a;
    font-size: 13px;
    font-weight: 700;
    padding: 5px 14px;
    border-radius: 999px;
    box-shadow: 0 2px 8px rgba(166, 58, 58, 0.09);
    z-index: 3;
  }
  .footer {
    margin-top: 10px;
    background: #0f2a4a;
    color: #f8fafc;
    border-radius: 8px;
    padding: 10px 18px;
    text-align: center;
    font-size: 13.5px;
    font-weight: 600;
  }
  .footer .sep { color: #d4a84f; margin: 0 8px; }
</style>
</head>
<body>
  <div class="subtitle-bar">
    <div class="subtitle-pill">
      چرخه شش‌مرحله‌ای <span class="ltr">DSRM</span> و حلقه بازگشت ارزیابی تکوینی (<span class="ltr">Peffers et al., 2007; Venable et al., 2016</span>)
    </div>
  </div>
  <div class="canvas">
    <!-- Top Row (RTL: right=1, mid=2, left=3) -->
    <div class="row top">
      <div class="card c1">
        <h2>۱. شناسایی مسئله و انگیزه</h2>
        <p>گلوگاه پایش صندوق‌ها و تحلیل رقبا در واحد مدیریت محصول آی‌بی‌شاپ (<span class="ltr">Q01</span>)</p>
      </div>
      <div class="card c2">
        <h2>۲. تعیین اهداف راه‌حل</h2>
        <p>تدوین نیازمندی‌های شش‌گانه (<span class="ltr">R01–R08</span>) و آستانه‌های پذیرش پیش از آزمون</p>
      </div>
      <div class="card c3">
        <h2>۳. طراحی و توسعه مصنوع</h2>
        <p>معماری <span class="ltr">Hybrid RAG</span> + موتور قطعی پایتون + <span class="ltr">RBAC</span> + رابط وب فارسی (<span class="ltr">D01–D07</span>)</p>
      </div>
    </div>

    <div class="feedback-badge">چرخه بازخورد ارزیابی تکوینی و اصلاح (<span class="ltr">dev_set</span>)</div>

    <!-- Bottom Row (RTL: right=6, mid=5, left=4 so flow is 3 -> down to 4 -> right to 5 -> right to 6) -->
    <div class="row bottom">
      <div class="card c6">
        <h2>۶. انتقال نتایج و دانش طراحی</h2>
        <p>پایان‌نامه ۶ فصلی، بسته قابل بازتولید (<span class="ltr">Git / Docker</span>)، اصول طراحی فین‌تک و دفاع</p>
      </div>
      <div class="card c5">
        <h2>۵. ارزیابی سه‌سطحی و تحلیل خطا</h2>
        <p>مقایسه با خطوط مبنا (<span class="ltr">B0–B2</span>)، آزمون <span class="ltr">Ablation</span>، خطای بحرانی و ارزیابی کاربری (<span class="ltr">T01–T06</span>)</p>
      </div>
      <div class="card c4">
        <h2>۴. نمایش کاربرد (<span class="ltr">Demonstration</span>)</h2>
        <p>اجرای سناریوهای واقعی مدیر محصول روی داده‌های عمومی (<span class="ltr">PUBLIC_REAL</span>) و ساختگی (<span class="ltr">SYNTHETIC</span>)</p>
      </div>
    </div>

    <svg class="arrows" viewBox="0 0 1184 425">
      <defs>
        <marker id="arr-navy" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#0f2a4a"/></marker>
        <marker id="arr-teal" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#116a7b"/></marker>
        <marker id="arr-purp" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#5b3e96"/></marker>
        <marker id="arr-gold" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#b4832c"/></marker>
        <marker id="arr-red" markerWidth="10" markerHeight="10" refX="8" refY="5" orient="auto"><path d="M0,1 L9,5 L0,9 z" fill="#a63a3a"/></marker>
      </defs>
      <!-- 1 (right: x=816..1184) -> 2 (mid: x=408..776) -->
      <line x1="816" y1="72" x2="780" y2="72" stroke="#0f2a4a" stroke-width="2.8" marker-end="url(#arr-navy)"/>
      <!-- 2 (mid: x=408..776) -> 3 (left: x=0..368) -->
      <line x1="408" y1="72" x2="372" y2="72" stroke="#116a7b" stroke-width="2.8" marker-end="url(#arr-teal)"/>
      <!-- 3 (top-left) -> 4 (bottom-left) -->
      <line x1="184" y1="143" x2="184" y2="225" stroke="#5b3e96" stroke-width="2.8" marker-end="url(#arr-purp)"/>
      <!-- 4 (bottom-left: x=0..368) -> 5 (bottom-mid: x=408..776) -->
      <line x1="368" y1="300" x2="404" y2="300" stroke="#b4832c" stroke-width="2.8" marker-end="url(#arr-gold)"/>
      <!-- 5 (bottom-mid: x=408..776) -> 6 (bottom-right: x=816..1184) -->
      <line x1="776" y1="300" x2="812" y2="300" stroke="#a63a3a" stroke-width="2.8" marker-end="url(#arr-red)"/>
      <!-- Feedback dashed arrow: 5 (top-left) -> 3 (bottom-right) -->
      <path d="M 555 228 C 485 178, 355 178, 292 146" fill="none" stroke="#a63a3a" stroke-width="2.4" stroke-dasharray="7,5" marker-end="url(#arr-red)"/>
    </svg>
  </div>
  <div class="footer">
    ثبت مستمر شواهد از روز اول: دفتر تصمیم طراحی (<span class="ltr">D01–D07</span>)
    <span class="sep">|</span> دفتر تغییرات (<span class="ltr">Change Log</span>)
    <span class="sep">|</span> لاگ آزمایش‌ها (<span class="ltr">Experiment Log</span>)
    <span class="sep">|</span> ماتریس ردیابی (<span class="ltr">Q → R → D → F → T</span>)
  </div>
</body>
</html>
"""

FIG2_HTML = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8" />
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    width: 1240px;
    background: #ffffff;
    font-family: "DanaFaNum", "B Mitra", "Tahoma", sans-serif;
    color: #1f2937;
    padding: 20px 28px 18px 28px;
  }
  .subtitle-bar {
    display: flex;
    justify-content: center;
    margin-bottom: 16px;
  }
  .subtitle-pill {
    background: #f4f7fa;
    border: 1.5px solid #cbd5e1;
    border-right: 4px solid #0f2a4a;
    color: #0f2a4a;
    font-size: 14.5px;
    font-weight: 700;
    padding: 7px 20px;
    border-radius: 8px;
  }
  .stack { display: flex; flex-direction: column; gap: 11px; align-items: center; }
  .layer {
    width: 1140px;
    border-radius: 11px;
    padding: 13px 22px;
    border: 1.8px solid;
    border-right: 6px solid;
    text-align: center;
    box-shadow: 0 3px 10px rgba(15, 42, 74, 0.06);
  }
  .layer h2 { font-size: 16.5px; font-weight: 800; margin-bottom: 5px; }
  .layer p { font-size: 14px; line-height: 1.65; color: #334155; font-weight: 500; }
  .l1 { background: #f4f7fa; border-color: #cbd5e1; border-right-color: #0f2a4a; } .l1 h2 { color: #0f2a4a; }
  .l2 { background: #fdf8ee; border-color: #e6d3a7; border-right-color: #b4832c; width: 1040px; } .l2 h2 { color: #8c621b; }
  .l4 { background: #fdf2f2; border-color: #e8c6c6; border-right-color: #a63a3a; } .l4 h2 { color: #8c2a2a; }
  .l5 { background: #0f2a4a; border-color: #0f2a4a; border-right-color: #d4a84f; padding: 11px 20px; }
  .l5 h2 { color: #f8fafc; font-size: 15px; margin-bottom: 0; font-weight: 700; }
  .dual {
    width: 1140px;
    display: flex;
    gap: 24px;
  }
  .branch {
    flex: 1;
    border-radius: 11px;
    padding: 14px 20px;
    border: 1.8px solid;
    border-top: 5px solid;
    text-align: right;
    box-shadow: 0 3px 10px rgba(15, 42, 74, 0.06);
  }
  .branch h2 { font-size: 16px; font-weight: 800; margin-bottom: 9px; text-align: center; }
  .branch ul { list-style: none; font-size: 13.8px; line-height: 1.8; color: #334155; font-weight: 500; }
  .branch li { margin-bottom: 2px; }
  .branch li::before { content: "▪ "; font-weight: 800; color: inherit; }
  .b-rag { background: #edf6f7; border-color: #b7d9dd; border-top-color: #116a7b; } .b-rag h2 { color: #0e5866; }
  .b-py  { background: #f5f3fa; border-color: #d4cae8; border-top-color: #5b3e96; } .b-py h2  { color: #4c2f85; }
  .arrow-down {
    font-size: 17px;
    font-weight: 900;
    color: #0f2a4a;
    line-height: 1;
    margin: -5px 0;
  }
  .dual-arrows {
    width: 1140px;
    display: flex;
    justify-content: space-around;
    font-size: 17px;
    font-weight: 900;
    color: #0f2a4a;
    line-height: 1;
    margin: -5px 0;
  }
  .ltr {
    direction: ltr;
    unicode-bidi: embed;
    font-family: "Segoe UI", "Calibri", sans-serif;
    font-weight: 700;
    font-size: 13px;
  }
  .sep { color: #94a3b8; margin: 0 7px; font-weight: 700; }
</style>
</head>
<body>
  <div class="subtitle-bar">
    <div class="subtitle-pill">
      معماری پنج‌لایه ماژولار و جریان داده سامانه <span class="ltr">MVP</span> — <span class="ltr">Hybrid RAG</span> + موتور قطعی پایتون + <span class="ltr">Pre-Retrieval RBAC</span>
    </div>
  </div>
  <div class="stack">
    <div class="layer l1">
      <h2>لایه ۱: رابط کاربری مدیریتی فارسی (<span class="ltr">RTL — React + Vite + Tailwind | D07</span>)</h2>
      <p>ورود پرسش فارسی<span class="sep">|</span>کارت استناد و نقل‌قول شاهد (<span class="ltr">F01</span>)<span class="sep">|</span>سوییچ نقش کاربری (<span class="ltr">F04</span>)<span class="sep">|</span>بازبینی انسانی و بازخورد (<span class="ltr">F05</span>)<span class="sep">|</span>داشبورد مقایسه خط مبنا (<span class="ltr">F07</span>)</p>
    </div>
    <div class="arrow-down">▼</div>
    <div class="layer l2">
      <h2>لایه ۲: کنترل دسترسی پیشینی (<span class="ltr">Pre-Retrieval RBAC</span>) و مسیریاب پرسش (<span class="ltr">FastAPI — D06</span>)</h2>
      <p>فیلتر قطعی سطح دسترسی (<span class="ltr">public / product_team / executive_only</span>) پیش از بازیابی + تشخیص نوع پرسش: اسنادی، محاسباتی جدولی، ترکیبی یا خارج از دامنه</p>
    </div>
    <div class="dual-arrows"><span>▼</span><span>▼</span></div>
    <div class="dual">
      <div class="branch b-rag">
        <h2>شاخه الف: موتور بازیابی ترکیبی فارسی (<span class="ltr">Hybrid RAG — D01, D05</span>)</h2>
        <ul>
          <li>نرمال‌ساز فارسی (یکسان‌سازی ی/ک، ارقام و نیم‌فاصله) و قطعه‌بندی جدول‌محور</li>
          <li>جست‌وجوی ترکیبی <span class="ltr">BM25</span> + برداری معنایی + ادغام رتبه‌ای معکوس (<span class="ltr">RRF</span>)</li>
          <li>مخزن اسناد عمومی واقعی (<span class="ltr">PUBLIC_REAL</span>: امیدنامه‌ها و شرایط صندوق‌ها)</li>
        </ul>
      </div>
      <div class="branch b-py">
        <h2>شاخه ب: موتور محاسباتی قطعی پایتون (<span class="ltr">Analytics Engine — D02</span>)</h2>
        <ul>
          <li>اجرای توابع مجاز و از پیش تعریف‌شده <span class="ltr">Pandas/NumPy</span> (بدون <span class="ltr">exec/eval</span> آزاد)</li>
          <li>رتبه‌بندی صندوق‌ها، اختلاف نرخ سود/کارمزد و فیلتر چندشرطی رقبا</li>
          <li>جداول بنچمارک با برچسب شفاف منشأ (<span class="ltr">PUBLIC_REAL</span> و <span class="ltr">SYNTHETIC</span>)</li>
        </ul>
      </div>
    </div>
    <div class="dual-arrows"><span>▼</span><span>▼</span></div>
    <div class="layer l4">
      <h2>لایه ۴: گاردریل کفایت شواهد + روتر چندارائه‌دهنده مدل زبانی (<span class="ltr">D04, D06</span>)</h2>
      <p>امتناع شفاف در کمبود شواهد (<span class="ltr">F03</span>)<span class="sep">|</span>روتر <span class="ltr">LLM</span> (مدل اقتصادی در برابر پیشرفته / رپر داخلی / حالت آفلاین <span class="ltr">Extractive</span>)<span class="sep">|</span>الزام ارجاع دقیق به شناسه سند و نقل‌قول شاهد</p>
    </div>
    <div class="arrow-down">▼</div>
    <div class="layer l5">
      <h2>لایه ۵: ثبت ممیزی (<span class="ltr">SQLite Audit Log</span>)، سنجش تأخیر/توکن/هزینه و ارزیابی قفل‌شده (<span class="ltr">locked_test_set — T01–T06</span>)</h2>
    </div>
  </div>
</body>
</html>
"""


def trim_whitespace(img_path: Path, pad: int = 16) -> None:
    im = Image.open(img_path).convert("RGB")
    bg = Image.new("RGB", im.size, (255, 255, 255))
    diff = ImageChops.difference(im, bg)
    bbox = diff.getbbox()
    if bbox:
        left = max(0, bbox[0] - pad)
        top = max(0, bbox[1] - pad)
        right = min(im.width, bbox[2] + pad)
        bottom = min(im.height, bbox[3] + pad)
        im = im.crop((left, top, right, bottom))
        im.save(img_path, dpi=(300, 300))


def render_html(html_content: str, out_png: Path, width: int = 1280, height: int = 900) -> None:
    with tempfile.NamedTemporaryFile("w", suffix=".html", encoding="utf-8", delete=False) as tf:
        tf.write(html_content)
        html_path = tf.name
    try:
        url = "file:///" + html_path.replace("\\", "/")
        cmd = [
            EDGE,
            "--headless=new",
            "--disable-gpu",
            "--hide-scrollbars",
            f"--window-size={width},{height}",
            "--force-device-scale-factor=2",
            f"--screenshot={out_png}",
            url,
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if res.returncode != 0:
            raise RuntimeError(f"Edge screenshot failed: {res.stderr}")
        trim_whitespace(out_png, pad=18)
        print("Rendered & trimmed:", out_png)
    finally:
        if os.path.exists(html_path):
            os.remove(html_path)


if __name__ == "__main__":
    render_html(FIG1_HTML, OUT_DIR / "fig1_dsrm_process.png", width=1280, height=760)
    render_html(FIG2_HTML, OUT_DIR / "fig2_architecture.png", width=1280, height=920)

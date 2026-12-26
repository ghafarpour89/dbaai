"""Generate publication-grade Persian RTL evaluation charts via HTML/SVG + Edge Headless.

Reads REAL numbers directly from docs/03_evaluation/eval_results_summary.json.
Produces:
  - docs/03_evaluation/figures/fig3_baseline_ablation.png
  - docs/03_evaluation/figures/fig4_category_latency.png

Usage:
    .\.venv\Scripts\python.exe scripts/generate_eval_figures.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from PIL import Image, ImageChops

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
SUMMARY_PATH = ROOT / "docs" / "03_evaluation" / "eval_results_summary.json"
OUT_DIR = ROOT / "docs" / "03_evaluation" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
EDGE = next((p for p in EDGE_CANDIDATES if os.path.exists(p)), None)
if not EDGE:
    raise RuntimeError("Microsoft Edge not found for headless chart rendering.")


def render_html_to_png(html: str, out_path: Path, width: int = 1280, height: int = 900) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        html_file = Path(tmp) / "chart.html"
        raw_png = Path(tmp) / "raw.png"
        html_file.write_text(html, encoding="utf-8")
        cmd = [
            EDGE,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--hide-scrollbars",
            "--force-device-scale-factor=2",
            f"--window-size={width},{height}",
            f"--screenshot={raw_png}",
            html_file.as_uri(),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        img = Image.open(raw_png).convert("RGB")
        bg = Image.new("RGB", img.size, (255, 255, 255))
        diff = ImageChops.difference(img, bg)
        bbox = diff.getbbox()
        if bbox:
            pad = 24
            x0 = max(0, bbox[0] - pad)
            y0 = max(0, bbox[1] - pad)
            x1 = min(img.width, bbox[2] + pad)
            y1 = min(img.height, bbox[3] + pad)
            img = img.crop((x0, y0, x1, y1))
        img.save(out_path, dpi=(300, 300))


def build_fig3_html(runs: dict) -> str:
    order = [
        ("MVP_v1_0_frozen", "نسخه نهایی MVP (v1.0-frozen)", "#1e8449"),
        ("Ablation_no_dense_rrf", "حذف برداری + RRF", "#2874a6"),
        ("Ablation_no_persian_prep", "حذف نرمال‌ساز/جدول", "#7d3c98"),
        ("Ablation_no_guardrail", "حذف گاردریل امتناع", "#d4ac0d"),
        ("Ablation_no_python_engine", "حذف موتور پایتون", "#ca6f1e"),
        ("B1_bm25_only", "خط مبنا B1 (BM25 خام)", "#c0392b"),
    ]
    rows_html = []
    for key, label, color in order:
        if key not in runs:
            continue
        r = runs[key]
        r5 = round(r["recall_at_5"] * 100, 1)
        faith = r["citation_faithfulness_pct"]
        num = r["numerical_accuracy_pct"]
        abst = r["abstention_accuracy_pct"]
        crit = r["critical_error_rate_pct"]
        rows_html.append(
            f"""
            <tr>
              <td class="lbl"><span class="dot" style="background:{color}"></span>{label}</td>
              <td><div class="bar-wrap"><div class="bar" style="width:{r5}%;background:{color}"></div><span>{r5}%</span></div></td>
              <td><div class="bar-wrap"><div class="bar" style="width:{faith}%;background:{color}"></div><span>{faith}%</span></div></td>
              <td><div class="bar-wrap"><div class="bar" style="width:{num}%;background:{color}"></div><span>{num}%</span></div></td>
              <td><div class="bar-wrap"><div class="bar" style="width:{abst}%;background:{color}"></div><span>{abst}%</span></div></td>
              <td><div class="bar-wrap"><div class="bar crit" style="width:{crit}%"></div><span class="crit-txt">{crit}%</span></div></td>
            </tr>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1220px; background: #fff; font-family: "B Mitra", "Tahoma", "Segoe UI", sans-serif; color: #1b2631; padding: 26px 30px; }}
  h1 {{ font-size: 21px; font-weight: 800; color: #0f2c4c; text-align: center; margin-bottom: 6px; }}
  p.sub {{ font-size: 13.5px; color: #566573; text-align: center; margin-bottom: 20px; }}
  table {{ width: 100%; border-collapse: separate; border-spacing: 0 10px; }}
  th {{ font-size: 13.5px; font-weight: 800; color: #0f2c4c; background: #edf2f7; padding: 10px 8px; text-align: center; border-bottom: 2px solid #cbd5e1; }}
  th.lbl-h {{ text-align: right; padding-right: 12px; width: 245px; }}
  td {{ padding: 8px 8px; background: #fafbfc; border-top: 1px solid #e2e8f0; border-bottom: 1px solid #e2e8f0; vertical-align: middle; }}
  td.lbl {{ font-size: 13.5px; font-weight: 700; text-align: right; padding-right: 12px; border-right: 1px solid #e2e8f0; border-radius: 0 8px 8px 0; }}
  td:last-child {{ border-left: 1px solid #e2e8f0; border-radius: 8px 0 0 8px; }}
  .dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-left: 8px; vertical-align: middle; }}
  .bar-wrap {{ position: relative; background: #e9eef5; height: 24px; border-radius: 6px; overflow: hidden; display: flex; align-items: center; }}
  .bar {{ height: 100%; border-radius: 6px; opacity: 0.88; }}
  .bar.crit {{ background: #e74c3c; }}
  .bar-wrap span {{ position: absolute; left: 8px; font-size: 12px; font-weight: 700; color: #0f172a; direction: ltr; font-family: "Segoe UI", Tahoma, sans-serif; }}
  .bar-wrap span.crit-txt {{ color: #922b21; }}
  .note {{ margin-top: 14px; font-size: 12.5px; color: #475569; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 9px 14px; text-align: center; }}
</style>
</head>
<body>
  <h1>شکل ۳: مقایسه عملکرد نسخه نهایی (MVP v1.0-frozen) در برابر خط مبنا (B1) و آزمون‌های حذف مؤلفه (Ablation)</h1>
  <p class="sub">اجرای تک‌باره روی مجموعه آزمون قفل‌شده ۶۰ سؤالی (locked_test_set.json) — تمام مقادیر مستقیماً از خروجی کد ارزیابی استخراج شده‌اند</p>
  <table>
    <thead>
      <tr>
        <th class="lbl-h">پیکربندی سامانه</th>
        <th>Recall@5 (%) ↑</th>
        <th>وفاداری استناد (%) ↑</th>
        <th>صحت عددی (%) ↑</th>
        <th>صحت امتناع (%) ↑</th>
        <th>خطای بحرانی (%) ↓</th>
      </tr>
    </thead>
    <tbody>
      {''.join(rows_html)}
    </tbody>
  </table>
  <div class="note">نکته علمی: در شاخص‌های بازیابی، وفاداری استناد، صحت عددی و امتناع، مقدار بالاتر مطلوب است (↑)؛ در شاخص خطای بحرانی، مقدار کمتر (هدف ≤ ۲٪) مطلوب است (↓).</div>
</body>
</html>"""


def build_fig4_html(runs: dict) -> str:
    mvp = runs["MVP_v1_0_frozen"]
    b1 = runs["B1_bm25_only"]
    cats = [
        ("normal_doc", "اسنادی عادی (۲۵ سؤال)"),
        ("comparative_numerical", "مقایسه‌ای-عددی (۲۰ سؤال)"),
        ("out_of_scope", "خارج از دامنه / امتناع (۱۰ سؤال)"),
        ("rbac_adversarial", "امنیت RBAC و ضدتزریق (۵ سؤال)"),
    ]
    cat_rows = []
    for k, label in cats:
        mv = mvp["category_pass_rate_pct"].get(k, 0.0)
        bv = b1["category_pass_rate_pct"].get(k, 0.0)
        cat_rows.append(
            f"""
            <div class="cat-item">
              <div class="cat-title">{label}</div>
              <div class="dual-bars">
                <div class="brow"><span class="tag mvp-t">MVP</span><div class="track"><div class="fill mvp-f" style="width:{mv}%"></div></div><span class="val">{mv}%</span></div>
                <div class="brow"><span class="tag b1-t">B1</span><div class="track"><div class="fill b1-f" style="width:{bv}%"></div></div><span class="val">{bv}%</span></div>
              </div>
            </div>
            """
        )

    lat_items = [
        ("MVP_v1_0_frozen", "MVP نهایی (Hybrid+Py)"),
        ("Ablation_no_dense_rrf", "بدون Dense+RRF"),
        ("Ablation_no_python_engine", "بدون موتور پایتون"),
        ("B1_bm25_only", "خط مبنا B1 (BM25)"),
    ]
    max_lat = max(max(runs[k]["latency_p95_ms"] for k, _ in lat_items if k in runs), 50.0)
    lat_rows = []
    for k, label in lat_items:
        if k not in runs:
            continue
        p50 = runs[k]["latency_p50_ms"]
        p95 = runs[k]["latency_p95_ms"]
        w50 = min(100.0, round(100.0 * p50 / max_lat, 1))
        w95 = min(100.0, round(100.0 * p95 / max_lat, 1))
        lat_rows.append(
            f"""
            <div class="lat-row">
              <div class="lat-lbl">{label}</div>
              <div class="lat-bars">
                <div class="brow"><span class="tag p50-t">p50</span><div class="track"><div class="fill p50-f" style="width:{w50}%"></div></div><span class="val">{p50} ms</span></div>
                <div class="brow"><span class="tag p95-t">p95</span><div class="track"><div class="fill p95-f" style="width:{w95}%"></div></div><span class="val">{p95} ms</span></div>
              </div>
            </div>
            """
        )

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8" />
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ width: 1220px; background: #fff; font-family: "B Mitra", "Tahoma", "Segoe UI", sans-serif; color: #1b2631; padding: 26px 30px; }}
  h1 {{ font-size: 21px; font-weight: 800; color: #0f2c4c; text-align: center; margin-bottom: 6px; }}
  p.sub {{ font-size: 13.5px; color: #566573; text-align: center; margin-bottom: 20px; }}
  .grid {{ display: flex; gap: 24px; }}
  .panel {{ flex: 1; background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 12px; padding: 18px 20px; }}
  .panel h2 {{ font-size: 16px; font-weight: 800; color: #154360; margin-bottom: 14px; border-bottom: 1.5px solid #e2e8f0; padding-bottom: 8px; }}
  .cat-item, .lat-row {{ margin-bottom: 14px; }}
  .cat-title, .lat-lbl {{ font-size: 13.5px; font-weight: 700; margin-bottom: 6px; color: #1e293b; }}
  .brow {{ display: flex; align-items: center; gap: 8px; margin-bottom: 5px; }}
  .tag {{ width: 42px; text-align: center; font-size: 11px; font-weight: 700; padding: 2px 4px; border-radius: 4px; font-family: "Segoe UI", sans-serif; }}
  .mvp-t {{ background: #d4efdf; color: #145a32; }}
  .b1-t {{ background: #fadbd8; color: #78281f; }}
  .p50-t {{ background: #d6eaf8; color: #1b4f72; }}
  .p95-t {{ background: #fdebd0; color: #7e5109; }}
  .track {{ flex: 1; background: #e2e8f0; height: 16px; border-radius: 5px; overflow: hidden; }}
  .fill {{ height: 100%; border-radius: 5px; }}
  .mvp-f {{ background: #1e8449; }}
  .b1-f {{ background: #c0392b; }}
  .p50-f {{ background: #2980b9; }}
  .p95-f {{ background: #d35400; }}
  .val {{ width: 68px; text-align: left; font-size: 12px; font-weight: 700; direction: ltr; font-family: "Segoe UI", sans-serif; color: #0f172a; }}
  .footer {{ margin-top: 14px; font-size: 12.5px; color: #334155; text-align: center; }}
</style>
</head>
<body>
  <h1>شکل ۴: نرخ موفقیت به تفکیک ۴ دسته بنچمارک ۶۰ سؤالی و مقایسه تأخیر پاسخ‌گویی (p50 / p95)</h1>
  <p class="sub">آستانه پذیرش تأخیر حالت آفلاین (R04 / T05): p95 ≤ 3000 میلی‌ثانیه | وضعیت MVP: کاملاً زیر آستانه</p>
  <div class="grid">
    <div class="panel">
      <h2>الف) نرخ موفقیت کامل به تفکیک دسته سؤال (MVP در برابر B1)</h2>
      {''.join(cat_rows)}
    </div>
    <div class="panel">
      <h2>ب) تأخیر پاسخ‌گویی بر حسب میلی‌ثانیه (p50 و p95)</h2>
      {''.join(lat_rows)}
    </div>
  </div>
  <div class="footer">منبع داده نمودار: خروجی قفل‌شده <code>docs/03_evaluation/eval_results_summary.json</code> (حالت extractive_offline)</div>
</body>
</html>"""


def main() -> None:
    data = json.loads(SUMMARY_PATH.read_text(encoding="utf-8"))
    runs = data["runs"]

    fig3 = OUT_DIR / "fig3_baseline_ablation.png"
    fig4 = OUT_DIR / "fig4_category_latency.png"

    render_html_to_png(build_fig3_html(runs), fig3, width=1280, height=760)
    render_html_to_png(build_fig4_html(runs), fig4, width=1280, height=700)
    print(f"Generated {fig3} ({fig3.stat().st_size} bytes)")
    print(f"Generated {fig4} ({fig4.stat().st_size} bytes)")


if __name__ == "__main__":
    main()

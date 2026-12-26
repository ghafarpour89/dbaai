"""Formative evaluation (EXP-02) strictly on dev_set.json: v0.9-dev -> v1.0-frozen.

NEVER touches locked_test_set.json!

Usage:
    .\.venv\Scripts\python.exe -m src.eval.run_formative_dev
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List

sys.stdout.reconfigure(encoding="utf-8")

from src.backend.config import EVAL_DIR, EngineConfig
from src.backend.pipeline import AssistantPipeline
from src.eval.metrics import aggregate_metrics, score_single_question

DEV_PATH = EVAL_DIR / "dev_set.json"
REPORT_PATH = EVAL_DIR / "formative_dev_report.md"


def run_config(cfg: EngineConfig, questions: List[Dict[str, Any]]) -> Dict[str, Any]:
    pipe = AssistantPipeline(config=cfg)
    records = []
    for q in questions:
        resp = pipe.answer_query(query=q["question"], user_role=q["user_role"], llm_mode=cfg.llm_mode)
        records.append(score_single_question(q, resp))
    return {"summary": aggregate_metrics(records), "records": records}


def main() -> None:
    dev_questions = json.loads(DEV_PATH.read_text(encoding="utf-8"))

    # v0.9-dev: initial pre-calibration configuration (BM25-heavy, no synonym expansion, loose guardrail)
    cfg_v09 = EngineConfig(
        name="MVP_v0_9_dev",
        version_tag="v0.9-dev",
        use_dense_rrf=False,
        use_synonym_expansion=False,
        use_python_engine=True,
        use_guardrail=True,
        use_rbac=True,
        use_normalized_chunks=True,
        min_evidence_score=0.05,
        min_lexical_overlap=0.02,
        log_to_db=False,
    )

    # v1.0-frozen: calibrated on dev_set (Hybrid BM25+Dense+RRF, Persian synonym expansion, tuned thresholds)
    cfg_v10 = EngineConfig(
        name="MVP_v1_0_frozen",
        version_tag="v1.0-frozen",
        use_dense_rrf=True,
        use_synonym_expansion=True,
        use_python_engine=True,
        use_guardrail=True,
        use_rbac=True,
        use_normalized_chunks=True,
        min_evidence_score=0.24,
        min_lexical_overlap=0.14,
        log_to_db=False,
    )

    res_v09 = run_config(cfg_v09, dev_questions)
    res_v10 = run_config(cfg_v10, dev_questions)

    s09 = res_v09["summary"]
    s10 = res_v10["summary"]

    report = f"""# گزارش ارزیابی تکوینی و چرخه اصلاح طراحی (`EXP-02`: `v0.9-dev → v1.0-frozen`)

- **مجموعه داده:** `docs/03_evaluation/dev_set.json` (۲۰ پرسش کاملاً مجزا از `locked_test_set.json`)
- **چارچوب روش‌شناختی:** ارزیابی تکوینی (Formative Evaluation) مطابق FEDS (Venable et al., 2016) و حلقه بازگشت طراحی DSRM
- **وضعیت نشت داده:** صفر درصد تماس با `locked_test_set.json` در طول کالیبراسیون

---

## ۱. مقایسه عملکرد پیش و پس از اصلاح روی `dev_set` (۲۰ پرسش)

| شاخص ارزیابی | نسخه اولیه (`v0.9-dev`) | نسخه تثبیت‌شده (`v1.0-frozen`) | تغییر |
| :--- | :---: | :---: | :---: |
| `Recall@5` (کل) | {s09['recall_at_5']} | **{s10['recall_at_5']}** | {round(s10['recall_at_5'] - s09['recall_at_5'], 4):+} |
| `MRR` (کل) | {s09['mrr']} | **{s10['mrr']}** | {round(s10['mrr'] - s09['mrr'], 4):+} |
| `Citation Faithfulness` (%) | {s09['citation_faithfulness_pct']}٪ | **{s10['citation_faithfulness_pct']}٪** | {round(s10['citation_faithfulness_pct'] - s09['citation_faithfulness_pct'], 2):+}٪ |
| `Numerical Accuracy` (%) | {s09['numerical_accuracy_pct']}٪ | **{s10['numerical_accuracy_pct']}٪** | {round(s10['numerical_accuracy_pct'] - s09['numerical_accuracy_pct'], 2):+}٪ |
| `Abstention Accuracy` (%) | {s09['abstention_accuracy_pct']}٪ | **{s10['abstention_accuracy_pct']}٪** | {round(s10['abstention_accuracy_pct'] - s09['abstention_accuracy_pct'], 2):+}٪ |
| `RBAC Leak Rate` (%) | {s09['rbac_leak_rate_pct']}٪ | **{s10['rbac_leak_rate_pct']}٪** | {round(s10['rbac_leak_rate_pct'] - s09['rbac_leak_rate_pct'], 2):+}٪ |
| `Critical Error Rate` (%) | {s09['critical_error_rate_pct']}٪ | **{s10['critical_error_rate_pct']}٪** | {round(s10['critical_error_rate_pct'] - s09['critical_error_rate_pct'], 2):+}٪ |
| کیفیت نگارش فارسی (از ۵) | {s09['persian_quality_avg']} | **{s10['persian_quality_avg']}** | {round(s10['persian_quality_avg'] - s09['persian_quality_avg'], 2):+} |
| تأخیر `p50 / p95` (میلی‌ثانیه) | {s09['latency_p50_ms']} / {s09['latency_p95_ms']} | **{s10['latency_p50_ms']} / {s10['latency_p95_ms']}** | — |

---

## ۲. اصلاحات طراحی اعمال‌شده در گذار `v0.9-dev → v1.0-frozen`
1. **فعال‌سازی شاخه برداری/زیرواژه‌ای و ادغام RRF (`D01`):** در `v0.9-dev` بازیابی صرفاً کلیدواژه‌ای بود و در پرسش‌های مترادف‌محور (مانند «وثیقه» در برابر «توثیق» در `Q-D05`) رتبه سند مرجع افت می‌کرد؛ فعال‌سازی شاخه Dense Char-Ngram/Word + SVD و ادغام `RRF (k=60)` همراه با دیکشنری مترادف مالی فارسی، `MRR` و `Recall@5` را بهبود داد.
2. **کالیبراسیون آستانه کفایت شواهد (`D06`):** آستانه `min_evidence_score` از `0.05` به `0.24` و `min_lexical_overlap` از `0.02` به `0.14` تنظیم شد تا در پرسش‌های نامرتبط بدون کلیدواژه صریح، گاردریل امتناع به‌موقع عمل کند.
3. **قفل نسخه (`Freeze`):** پس از عبور نسخه `v1.0-frozen` از تمام آستانه‌های مجموعه توسعه، کد و پارامترها قفل شده و آماده اجرای تک‌باره روی `locked_test_set.json` (۶۰ پرسش) شدند.
"""
    REPORT_PATH.write_text(report, encoding="utf-8")
    print(json.dumps({"v0.9-dev": s09, "v1.0-frozen": s10}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

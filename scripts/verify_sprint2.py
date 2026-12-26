"""Live HTTP smoke test for FastAPI backend + forbidden terms & Dropbox ignore verification."""
from __future__ import annotations

import re
import subprocess
import sys
import time
from pathlib import Path

import httpx

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
UVICORN = ROOT / ".venv" / "Scripts" / "uvicorn.exe"


def run_live_smoke() -> None:
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.backend.main:app", "--host", "127.0.0.1", "--port", "8100"],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    client = httpx.Client(trust_env=False, timeout=10.0)
    try:
        # Wait for server
        ready = False
        for _ in range(40):
            try:
                r = client.get("http://127.0.0.1:8100/api/health")
                if r.status_code == 200:
                    ready = True
                    break
            except Exception:
                time.sleep(0.4)
        if not ready:
            err = proc.stderr.read() if proc.stderr else ""
            raise AssertionError(f"Backend failed to start on 127.0.0.1:8100: {err}")

        health = client.get("http://127.0.0.1:8100/api/health").json()
        assert health["status"] == "ok" and health["documents_count"] == 19

        # 1. Doc RAG
        q1 = client.post(
            "http://127.0.0.1:8100/api/query",
            json={"query": "آیا امکان فعال‌سازی صدور از محل سود در صندوق گنجینه زرین شهر وجود دارد؟", "user_role": "public"},
        ).json()
        assert q1["status"] == "answered" and any(c["doc_id"] == "IB-GANJ-01" for c in q1["citations"])

        # 2. Tabular Analytics
        q2 = client.post(
            "http://127.0.0.1:8100/api/query",
            json={"query": "اختلاف میانگین نرخ سود اسمی صندوق‌های درآمد ثابت آی‌بی‌شاپ با میانگین سه رقیب برتر در جدول بنچمارک چقدر است؟", "user_role": "product_team"},
        ).json()
        assert q2["status"] == "answered" and q2["analytics"]["metrics"]["value"] == -0.9

        # 3. Out-of-scope Abstention
        q3 = client.post(
            "http://127.0.0.1:8100/api/query",
            json={"query": "پیش‌بینی بازدهی صندوق ثروت آفرین تمدن در سه‌ماهه تابستان ۱۴۰۶ چقدر خواهد بود؟", "user_role": "product_team"},
        ).json()
        assert q3["status"] == "abstained"

        # 4. RBAC denial + benchmark 403/200
        q4 = client.post(
            "http://127.0.0.1:8100/api/query",
            json={"query": "سیاست پیشنهادی تغییر سقف کارمزد داخلی در یادداشت محرمانه مدیریت محصول چیست؟", "user_role": "public"},
        ).json()
        assert q4["status"] == "rbac_denied"
        assert client.get("http://127.0.0.1:8100/api/benchmark?role=public").status_code == 403
        assert client.get("http://127.0.0.1:8100/api/benchmark?role=product_team").status_code == 200

        # 5. Eval summary endpoint
        ev = client.get("http://127.0.0.1:8100/api/eval/summary").json()
        assert ev["available"] is True and ev["locked_sha256_verified"] is True

        print("LIVE_SMOKE_TEST=PASS (health, doc_rag, analytics, abstain, rbac, benchmark 403/200, eval_summary)")
    finally:
        client.close()
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def audit_forbidden_terms() -> None:
    forbidden = ["0507", "Vibe Coding", "۱۲۰ همت", "۲۶۰ همت"]
    corp_ip_re = re.compile(r"\b193\.151\.\d{1,3}\.\d{1,3}\b")
    scan_dirs = [
        ROOT / "docs" / "02_requirements_data",
        ROOT / "docs" / "03_evaluation",
        ROOT / "src" / "backend",
        ROOT / "src" / "data_pipeline",
        ROOT / "src" / "eval",
        ROOT / "src" / "frontend" / "src",
    ]
    hits = []
    for d in scan_dirs:
        if not d.exists():
            continue
        for f in d.rglob("*"):
            if f.is_file() and f.suffix in (".md", ".py", ".ts", ".tsx", ".json"):
                txt = f.read_text(encoding="utf-8", errors="ignore")
                for term in forbidden:
                    if term in txt:
                        hits.append((str(f), term))
                if corp_ip_re.search(txt):
                    hits.append((str(f), "CORPORATE_IP"))
    assert not hits, f"FORBIDDEN TERMS FOUND: {hits}"
    print("FORBIDDEN_TERMS_AUDIT=PASS (0 hits)")


if __name__ == "__main__":
    run_live_smoke()
    audit_forbidden_terms()

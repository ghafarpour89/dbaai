"""Capture a live screenshot of the running MVP Persian RTL UI for Thesis Ch. 5 & Defense Deck."""
from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path
import httpx
from PIL import Image

sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "docs" / "04_thesis_defense" / "figures"
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT_PNG = OUT_DIR / "fig5_mvp_ui_screenshot.png"

EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]
EDGE = next((p for p in EDGE_CANDIDATES if os.path.exists(p)), None)
if not EDGE:
    raise RuntimeError("Microsoft Edge not found.")


def main() -> None:
    backend = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "src.backend.main:app", "--host", "127.0.0.1", "--port", "8100"],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    frontend = subprocess.Popen(
        ["cmd", "/c", "npm", "run", "preview"],
        cwd=str(ROOT / "src" / "frontend"),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    client = httpx.Client(trust_env=False, timeout=2.0)
    try:
        # Wait for both servers
        for _ in range(40):
            try:
                r1 = client.get("http://127.0.0.1:8100/api/health")
                r2 = client.get("http://127.0.0.1:5178/")
                if r1.status_code == 200 and r2.status_code == 200:
                    break
            except Exception:
                time.sleep(0.4)
        else:
            raise RuntimeError("Servers failed to start for live UI capture.")

        time.sleep(0.8)
        raw_png = OUT_DIR / "_raw_ui.png"
        subprocess.run(
            [
                EDGE,
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--hide-scrollbars",
                "--force-device-scale-factor=2",
                "--virtual-time-budget=6000",
                "--window-size=1360,1280",
                f"--screenshot={raw_png}",
                "http://127.0.0.1:5178/?demo=1",
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        img = Image.open(raw_png).convert("RGB")
        img.save(OUT_PNG, dpi=(300, 300))
        raw_png.unlink(missing_ok=True)
        print(f"Captured live MVP UI screenshot: {OUT_PNG} ({OUT_PNG.stat().st_size} bytes, {img.size})")
    finally:
        client.close()
        for p in (frontend, backend):
            p.terminate()
            try:
                p.wait(timeout=5)
            except subprocess.TimeoutExpired:
                p.kill()
        # Clean up any child node process listening on 5178 if cmd wrapper spawned one
        subprocess.run(
            ["powershell", "-Command", "Get-NetTCPConnection -LocalPort 5178 -ErrorAction SilentlyContinue | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue }"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


if __name__ == "__main__":
    main()

"""Capture live GeoShield UI screenshots cleanly via Microsoft Edge CDP."""

from __future__ import annotations

import asyncio
import base64
import json
import subprocess
import time
from pathlib import Path

import httpx
import websockets

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
SCREENSHOT_DIR = ROOT / "screenshots"
REPORTS_DIR = ROOT / "reports"
PY_EXE = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

VIEWS = [
    ("overview", "01_overview_dashboard.png", 4.5),
    ("map", "02_live_gis_map.png", 5.0),
    ("incidents", "03_incident_management.png", 2.5),
    ("risk", "04_risk_intelligence.png", 2.5),
    ("hotspots", "05_hotspot_analysis.png", 5.0),
    ("resources", "06_emergency_resources.png", 4.5),
    ("import", "07_geographic_data_import.png", 2.0),
    ("analytics", "08_analytics_and_reports.png", 3.0),
    ("datasources", "09_data_sources.png", 2.5),
    ("about", "10_about_project.png", 2.0),
]


def wait_for_url(url: str, timeout: float = 35.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=2.0)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.4)
    raise RuntimeError(f"Timed out waiting for {url}")


async def cdp_capture_views(ws_url: str) -> None:
    async with websockets.connect(ws_url, max_size=50_000_000) as ws:
        msg_id = 1

        async def send(method: str, params: dict | None = None) -> dict:
            nonlocal msg_id
            cid = msg_id
            msg_id += 1
            await ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
            while True:
                raw = await ws.recv()
                data = json.loads(raw)
                if data.get("id") == cid:
                    return data

        await send("Page.enable")

        for tab_id, filename, wait_sec in VIEWS:
            out_png = SCREENSHOT_DIR / filename
            if out_png.exists() and out_png.stat().st_size > 20000:
                print(f"Skipping existing screenshot: {filename}")
                continue
            url = f"http://127.0.0.1:5173/?tab={tab_id}"
            await send("Page.navigate", {"url": url})
            await asyncio.sleep(wait_sec)
            res = await send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            png_b64 = res.get("result", {}).get("data", "")
            out_png.write_bytes(base64.b64decode(png_b64))
            print(f"Captured screenshot: {filename} ({out_png.stat().st_size / 1024:.1f} KB)")


def main() -> None:
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    backend_proc = subprocess.Popen(
        [str(PY_EXE), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
        cwd=str(BACKEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    frontend_proc = subprocess.Popen(
        ["cmd", "/c", "npx", "vite", "preview", "--host", "127.0.0.1", "--port", "5173"],
        cwd=str(FRONTEND_DIR),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    edge_proc = None

    try:
        wait_for_url("http://127.0.0.1:8000/api/v1/health")
        wait_for_url("http://127.0.0.1:5173/")
        print("GeoShield backend and frontend are LIVE.")

        edge_proc = subprocess.Popen(
            [
                str(EDGE_EXE),
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--remote-debugging-port=9222",
                "--window-size=1440,900",
                "--force-device-scale-factor=1.25",
                "about:blank",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        wait_for_url("http://127.0.0.1:9222/json/list")
        targets = httpx.get("http://127.0.0.1:9222/json/list", timeout=5.0).json()
        page_target = next(t for t in targets if t.get("type") == "page")
        asyncio.run(cdp_capture_views(page_target["webSocketDebuggerUrl"]))
    finally:
        for proc in (edge_proc, frontend_proc, backend_proc):
            if proc is not None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
        print("Cleaned up temporary browser & preview servers.")


if __name__ == "__main__":
    main()

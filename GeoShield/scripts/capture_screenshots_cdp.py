"""Capture live GeoShield UI screenshots and sample reports cleanly via Edge/Chrome CDP.

Usage:
    GeoShield\\backend\\.venv\\Scripts\\python.exe GeoShield\\scripts\\capture_screenshots_cdp.py [--force]
"""

from __future__ import annotations

import asyncio
import base64
import json
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
SCREENSHOT_DIR = ROOT / "screenshots"
REPORTS_DIR = ROOT / "reports"
PY_EXE = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"

try:
    import httpx
    import websockets
except ModuleNotFoundError as exc:
    if PY_EXE.exists() and Path(sys.executable).resolve() != PY_EXE.resolve():
        raise SystemExit(subprocess.call([str(PY_EXE), *sys.argv])) from exc
    raise SystemExit(
        f"Missing dependency ({exc.name}). Run this script using: {PY_EXE}"
    ) from exc

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]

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


def find_browser_executable() -> Path:
    for candidate in BROWSER_CANDIDATES:
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        "Neither Microsoft Edge nor Google Chrome was found in standard Program Files paths."
    )


def find_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def is_url_live(url: str) -> bool:
    try:
        return httpx.get(url, timeout=1.5).status_code == 200
    except Exception:
        return False


def wait_for_url(url: str, timeout: float = 35.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if is_url_live(url):
            return
        time.sleep(0.4)
    raise RuntimeError(f"Timed out waiting for {url}")


async def cdp_capture_views(ws_url: str, pending_views: list[tuple[str, str, float]]) -> None:
    async with websockets.connect(
        ws_url,
        max_size=50_000_000,
        open_timeout=10,
        close_timeout=5,
    ) as ws:
        msg_id = 1

        async def send(method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
            nonlocal msg_id
            cid = msg_id
            msg_id += 1
            await ws.send(json.dumps({"id": cid, "method": method, "params": params or {}}))
            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=20.0)
                data = json.loads(raw)
                if data.get("id") == cid:
                    return data

        await send("Page.enable")

        for tab_id, filename, wait_sec in pending_views:
            out_png = SCREENSHOT_DIR / filename
            url = f"http://127.0.0.1:5173/?tab={tab_id}"
            await send("Page.navigate", {"url": url})
            await asyncio.sleep(wait_sec)
            res = await send("Page.captureScreenshot", {"format": "png", "fromSurface": True})
            png_b64 = res.get("result", {}).get("data", "")
            if not png_b64:
                raise RuntimeError(f"Empty screenshot returned by CDP for {tab_id}")
            out_png.write_bytes(base64.b64decode(png_b64))
            print(f"Captured screenshot: {filename} ({out_png.stat().st_size / 1024:.1f} KB)")


def export_sample_reports() -> None:
    for endpoint, fname in [
        ("pdf", "GeoShield_Disaster_Intelligence_Report.pdf"),
        ("excel", "GeoShield_Analytics_Workbook.xlsx"),
        ("csv", "GeoShield_Incidents_Export.csv"),
    ]:
        resp = httpx.get(f"http://127.0.0.1:8000/api/v1/reports/export/{endpoint}", timeout=30.0)
        resp.raise_for_status()
        out_file = REPORTS_DIR / fname
        out_file.write_bytes(resp.content)
        print(f"Saved sample report: {out_file.name} ({len(resp.content)} bytes)")


def main() -> None:
    force = "--force" in sys.argv
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    pending_views: list[tuple[str, str, float]] = []
    for tab_id, filename, wait_sec in VIEWS:
        out_png = SCREENSHOT_DIR / filename
        if not force and out_png.exists() and out_png.stat().st_size > 20_000:
            print(f"Skipping existing screenshot: {filename} (pass --force to refresh)")
        else:
            pending_views.append((tab_id, filename, wait_sec))

    spawned: list[subprocess.Popen[bytes]] = []
    try:
        if not is_url_live("http://127.0.0.1:8000/api/v1/health"):
            spawned.append(
                subprocess.Popen(
                    [str(PY_EXE), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
                    cwd=str(BACKEND_DIR),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            )
            wait_for_url("http://127.0.0.1:8000/api/v1/health")

        if pending_views and not is_url_live("http://127.0.0.1:5173/"):
            spawned.append(
                subprocess.Popen(
                    ["cmd", "/c", "npx", "vite", "preview", "--host", "127.0.0.1", "--port", "5173"],
                    cwd=str(FRONTEND_DIR),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
            )
            wait_for_url("http://127.0.0.1:5173/")

        print("GeoShield backend and frontend are LIVE.")
        export_sample_reports()

        if not pending_views:
            print("All 10 screenshots already present (pass --force to recapture).")
            return

        browser_exe = find_browser_executable()
        cdp_port = find_free_port()
        with tempfile.TemporaryDirectory(prefix="geoshield_cdp_") as profile_dir:
            edge_proc = subprocess.Popen(
                [
                    str(browser_exe),
                    "--headless=new",
                    "--disable-gpu",
                    "--no-sandbox",
                    f"--user-data-dir={profile_dir}",
                    f"--remote-debugging-port={cdp_port}",
                    "--window-size=1440,900",
                    "--force-device-scale-factor=1.25",
                    "about:blank",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                wait_for_url(f"http://127.0.0.1:{cdp_port}/json/list")
                targets = httpx.get(f"http://127.0.0.1:{cdp_port}/json/list", timeout=5.0).json()
                page_target = next(t for t in targets if t.get("type") == "page")
                asyncio.run(cdp_capture_views(page_target["webSocketDebuggerUrl"], pending_views))
            finally:
                edge_proc.terminate()
                try:
                    edge_proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    edge_proc.kill()
    finally:
        for proc in reversed(spawned):
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        if spawned:
            print("Cleaned up temporary preview servers.")


if __name__ == "__main__":
    main()

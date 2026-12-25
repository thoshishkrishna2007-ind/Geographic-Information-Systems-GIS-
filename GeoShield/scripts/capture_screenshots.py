"""Start GeoShield backend & built frontend, export sample reports, and capture live UI screenshots via Edge."""

from __future__ import annotations

import subprocess
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = ROOT / "backend"
FRONTEND_DIR = ROOT / "frontend"
SCREENSHOT_DIR = ROOT / "screenshots"
REPORTS_DIR = ROOT / "reports"
PY_EXE = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

VIEWS = [
    ("overview", "01_overview_dashboard.png", 6500),
    ("map", "02_live_gis_map.png", 7500),
    ("incidents", "03_incident_management.png", 5500),
    ("risk", "04_risk_intelligence.png", 5500),
    ("hotspots", "05_hotspot_analysis.png", 7500),
    ("resources", "06_emergency_resources.png", 6500),
    ("import", "07_geographic_data_import.png", 4500),
    ("analytics", "08_analytics_and_reports.png", 6000),
    ("datasources", "09_data_sources.png", 5000),
    ("about", "10_about_project.png", 4500),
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
        time.sleep(0.5)
    raise RuntimeError(f"Timed out waiting for {url}")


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

    try:
        print("Waiting for GeoShield backend and frontend...")
        wait_for_url("http://127.0.0.1:8000/api/v1/health")
        wait_for_url("http://127.0.0.1:5173/")
        print("Both services are LIVE.")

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

        if not EDGE_EXE.exists():
            raise FileNotFoundError(f"Microsoft Edge not found at {EDGE_EXE}")

        for tab_id, filename, budget_ms in VIEWS:
            out_png = SCREENSHOT_DIR / filename
            if out_png.exists() and out_png.stat().st_size > 20000:
                print(f"Skipping existing screenshot: {filename}")
                continue
            url = f"http://127.0.0.1:5173/?tab={tab_id}"
            cmd = [
                str(EDGE_EXE),
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--hide-scrollbars",
                "--window-size=1440,900",
                f"--virtual-time-budget={min(budget_ms, 3500)}",
                f"--screenshot={out_png}",
                url,
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            size_kb = out_png.stat().st_size / 1024.0
            print(f"Captured screenshot: {filename} ({size_kb:.1f} KB)")
    finally:
        for proc in (frontend_proc, backend_proc):
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        print("Cleaned up temporary preview servers.")


if __name__ == "__main__":
    main()

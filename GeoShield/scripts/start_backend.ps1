# Start GeoShield FastAPI Backend (PowerShell)
$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path (Split-Path -Parent $scriptDir) "backend"
$uvicornExe = Join-Path $backendDir ".venv\Scripts\uvicorn.exe"

if (-not (Test-Path $uvicornExe)) {
    throw "Backend virtual environment not found at $uvicornExe. Run installation steps in docs/INSTALLATION_GUIDE.md first."
}

Set-Location $backendDir
& $uvicornExe app.main:app --host 127.0.0.1 --port 8000 --reload

# Start GeoShield React + Vite Frontend (PowerShell)
$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$frontendDir = Join-Path (Split-Path -Parent $scriptDir) "frontend"

Set-Location $frontendDir
if (-not (Test-Path (Join-Path $frontendDir "node_modules"))) {
    npm install
}
npm run dev -- --host 127.0.0.1 --port 5173

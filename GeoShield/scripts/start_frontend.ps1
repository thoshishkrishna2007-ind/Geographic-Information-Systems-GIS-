# Start GeoShield React + Vite Frontend (PowerShell)
$ErrorActionPreference = "Stop"
$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$frontendDir = Join-Path (Split-Path -Parent $scriptDir) "frontend"
Set-Location $frontendDir
npm run dev

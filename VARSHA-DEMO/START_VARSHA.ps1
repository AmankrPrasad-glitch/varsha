# VARSHA-DEMO — One-Command Local Startup Script
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path "node_modules")) {
    Write-Host "[VARSHA] Installing frontend dependencies..." -ForegroundColor Cyan
    npm install
}

Write-Host "[VARSHA] Starting Vite development server on http://localhost:5173 ..." -ForegroundColor Green
npm run dev

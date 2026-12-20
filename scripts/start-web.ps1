$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $Root "apps\web")
$env:VITE_API_BASE = "http://127.0.0.1:8082"
Write-Host "[XFAiMusicAgent] Web starting on http://127.0.0.1:3082"
Write-Host "[XFAiMusicAgent] API base: $env:VITE_API_BASE"
if (-not (Test-Path "node_modules")) {
  Write-Host "Installing npm dependencies..."
  npm.cmd install
}
npm.cmd run dev -- --host 127.0.0.1 --port 3082 --strictPort

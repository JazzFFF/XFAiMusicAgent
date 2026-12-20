$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location (Join-Path $Root "apps\api")
Write-Host "[XFAiMusicAgent] API starting on http://127.0.0.1:8082"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8082 --reload

# Start Worker — claims Jobs from shared apps/api SQLite
$ErrorActionPreference = "Stop"
$apiRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$workerMain = (Resolve-Path (Join-Path $apiRoot "..\worker\app\main.py")).Path
$env:PYTHONPATH = $apiRoot
if (-not $env:WORKER_POLL_SEC) { $env:WORKER_POLL_SEC = "1" }
Write-Host "API_ROOT=$apiRoot"
Write-Host "Worker=$workerMain"
python $workerMain

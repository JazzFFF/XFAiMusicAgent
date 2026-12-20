$ErrorActionPreference = "Stop"
$Scripts = $PSScriptRoot
Start-Process powershell -ArgumentList "-NoExit", "-File", (Join-Path $Scripts "start-api.ps1")
Start-Sleep -Seconds 2
Start-Process powershell -ArgumentList "-NoExit", "-File", (Join-Path $Scripts "start-web.ps1")
Write-Host "Started API :8082 and Web :3082 in separate windows."

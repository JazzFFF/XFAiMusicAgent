# 桌面源码开发：启动 API + Web + Tauri 壳
# 用法：.\scripts\start-desktop.ps1
# 可选：-SkipApi / -SkipWeb（本机已在跑时）· -DesktopOnly（只起壳）

param(
  [switch]$SkipApi,
  [switch]$SkipWeb,
  [switch]$DesktopOnly
)

$ErrorActionPreference = "Stop"
$Scripts = $PSScriptRoot
$Root = Split-Path -Parent $Scripts
$DesktopDir = Join-Path $Root "apps\desktop"

function Test-PortOpen([int]$Port) {
  try {
    $c = New-Object System.Net.Sockets.TcpClient
    $c.Connect("127.0.0.1", $Port)
    $c.Close()
    return $true
  } catch {
    return $false
  }
}

function Wait-Port([int]$Port, [int]$Seconds = 60) {
  Write-Host "[XFAiMusicAgent] Waiting for :$Port ..."
  for ($i = 0; $i -lt $Seconds; $i++) {
    if (Test-PortOpen $Port) {
      Write-Host "[XFAiMusicAgent] :$Port ready"
      return $true
    }
    Start-Sleep -Seconds 1
  }
  return $false
}

if (-not $DesktopOnly) {
  if (-not $SkipApi) {
    if (Test-PortOpen 8082) {
      Write-Host "[XFAiMusicAgent] API already on :8082 — skip start"
    } else {
      Start-Process powershell -ArgumentList "-NoExit", "-File", (Join-Path $Scripts "start-api.ps1")
    }
  }
  if (-not $SkipWeb) {
    if (Test-PortOpen 3082) {
      Write-Host "[XFAiMusicAgent] Web already on :3082 — skip start"
    } else {
      Start-Sleep -Seconds 1
      Start-Process powershell -ArgumentList "-NoExit", "-File", (Join-Path $Scripts "start-web.ps1")
    }
  }
  if (-not (Wait-Port 3082 90)) {
    Write-Error "Web :3082 not ready. Tauri devUrl is http://127.0.0.1:3082 — start Web first or use -DesktopOnly after Web is up."
  }
  if (-not (Test-PortOpen 8082)) {
    Write-Host "[XFAiMusicAgent] WARN: API :8082 not detected — login/API calls may fail until API is up."
  }
}

Set-Location $DesktopDir
Write-Host "[XFAiMusicAgent] Desktop (Tauri) source-dev"
Write-Host "[XFAiMusicAgent] loads http://127.0.0.1:3082 · API http://127.0.0.1:8082"
if (-not (Test-Path "node_modules")) {
  Write-Host "Installing desktop npm dependencies..."
  npm.cmd install
}
npm.cmd run dev

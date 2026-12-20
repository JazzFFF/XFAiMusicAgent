@echo off
setlocal
cd /d "%~dp0..\apps\web"
set VITE_API_BASE=http://127.0.0.1:8082
echo [XFAiMusicAgent] Web starting on http://127.0.0.1:3082
echo [XFAiMusicAgent] API base: %VITE_API_BASE%
if not exist node_modules (
  echo Installing npm dependencies...
  call npm.cmd install
)
call npm.cmd run dev -- --host 127.0.0.1 --port 3082 --strictPort

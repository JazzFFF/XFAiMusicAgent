@echo off
setlocal
cd /d "%~dp0"
start "XFAiMusicAgent-API" cmd /k "%~dp0start-api.bat"
timeout /t 2 /nobreak >nul
start "XFAiMusicAgent-Web" cmd /k "%~dp0start-web.bat"
echo Started API :8082 and Web :3082 in separate windows.

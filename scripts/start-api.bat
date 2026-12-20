@echo off
setlocal
cd /d "%~dp0..\apps\api"
echo [XFAiMusicAgent] API starting on http://127.0.0.1:8082
python -m uvicorn app.main:app --host 127.0.0.1 --port 8082 --reload

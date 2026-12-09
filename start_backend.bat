@echo off
title PolicyVision AI Backend
cd /d "%~dp0backend"
if not exist "%~dp0backend" cd /d "%~dp0"
echo Starting PolicyVision AI Backend on http://127.0.0.1:8000 ...
"%~dp0venv\Scripts\uvicorn.exe" app.main:app --host 127.0.0.1 --port 8000 --reload

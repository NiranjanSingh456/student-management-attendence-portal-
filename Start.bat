@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe goto install
py -3 -m venv .venv || python -m venv .venv || goto end
:install
.venv\Scripts\python.exe -m pip install -r backend\requirements.txt || goto end
cd backend
echo Open http://127.0.0.1:8001
..\.venv\Scripts\python.exe main.py
:end
pause

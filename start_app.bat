@echo off
title Smart Budget Agent Launcher
cd /d "%~dp0"

echo ============================================
echo   Smart Budget Agent - Starting...
echo ============================================
echo.

:: Kill old processes on ports 8000 and 8501
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do taskkill /F /PID %%a >nul 2>&1
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8501" ^| findstr "LISTENING"') do taskkill /F /PID %%a >nul 2>&1

:: Clear Python cache
if exist "frontend\__pycache__" rmdir /s /q "frontend\__pycache__"

echo [1/2] Starting Backend API on port 8000...
start "Backend API" cmd /k "cd /d %~dp0backend && ..\venv\Scripts\uvicorn main:app --reload --port 8000"

echo Waiting for backend to start...
timeout /t 5 /nobreak >nul

echo [2/2] Starting Streamlit UI on port 8501...
start "Streamlit UI" cmd /k "cd /d %~dp0frontend && ..\venv\Scripts\streamlit run app.py --server.port 8501"

echo.
echo ============================================
echo   Backend:   http://localhost:8000
echo   Streamlit: http://localhost:8501
echo ============================================
echo.
echo Keep BOTH terminal windows open while using the app.
pause

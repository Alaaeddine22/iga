@echo off
echo ========================================
echo  AGI Agent System - Startup Script
echo ========================================
echo.

REM Check if .env exists
if not exist .env (
    echo [SETUP] Copying .env.example to .env...
    copy .env.example .env
    echo [SETUP] Please edit .env and add your settings if needed.
    echo.
)

REM Create data directory
if not exist data mkdir data

echo [1/2] Starting FastAPI Backend...
echo       API: http://localhost:8000
echo       Docs: http://localhost:8000/docs
echo.
start cmd /k "cd /d %~dp0 && uvicorn api.main:app --reload --host 0.0.0.0 --port 8000"

REM Wait for backend to start
timeout /t 3 /nobreak >nul

echo [2/2] Starting React Frontend...
echo       UI: http://localhost:5173
echo.
start cmd /k "cd /d %~dp0\frontend && npm run dev"

echo.
echo ========================================
echo  Both servers are starting!
echo  Frontend: http://localhost:5173
echo  Backend:  http://localhost:8000
echo  API Docs: http://localhost:8000/docs
echo ========================================
echo.
pause

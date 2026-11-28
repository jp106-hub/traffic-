@echo off
title Smart City Intelligence System Launcher
echo ========================================================
echo Launching Smart City Intelligence System (SCIS)...
echo ========================================================
echo [1/3] Starting Backend API server on http://localhost:8000...
start "SCIS Backend (FastAPI)" cmd /k "cd /d %~dp0backend && python run.py"

echo Waiting 5 seconds for Backend API to initialize database...
timeout /t 5 /nobreak >nul

echo [2/3] Starting Frontend UI server on http://localhost:5173...
start "SCIS Frontend (Vite React)" cmd /k "cd /d %~dp0frontend && npm run dev"

echo Waiting 3 seconds for Vite server...
timeout /t 3 /nobreak >nul

echo [3/3] Opening browser at http://localhost:5173...
start http://localhost:5173

echo.
echo ========================================================
echo System is RUNNING!
echo.
echo  * Frontend URL: http://localhost:5173
echo  * Backend API : http://localhost:8000
echo  * Swagger Docs: http://localhost:8000/docs
echo.
echo LOGIN CREDENTIALS:
echo  * Email    : admin@smartcity.com
echo  * Password : Admin@123 (or admin123 or admin)
echo ========================================================
echo Keep the backend and frontend terminal windows open!
pause

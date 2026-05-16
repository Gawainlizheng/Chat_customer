@echo off
REM Windows Startup Script - Start Backend and Frontend Together

setlocal enabledelayedexpansion

echo.
echo ============================================================
echo   AI Customer Service System Startup Script
echo ============================================================
echo.

REM Get project root directory
set PROJECT_ROOT=%~dp0
cd /d "%PROJECT_ROOT%"

echo [1/4] Checking project structure...
if not exist "backend" (
    echo [ERROR] Backend directory not found
    pause
    exit /b 1
)
if not exist "frontend" (
    echo [ERROR] Frontend directory not found
    pause
    exit /b 1
)
echo [OK] Project structure verified

echo.
echo [2/4] Starting backend service...
echo Backend directory: %PROJECT_ROOT%backend
start "AI-Service-Backend" cmd /k "cd /d "%PROJECT_ROOT%backend" && call venv\Scripts\activate.bat && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

REM Wait for backend to start
timeout /t 3 /nobreak

echo.
echo [3/4] Starting frontend service...
echo Frontend directory: %PROJECT_ROOT%frontend
start "AI-Service-Frontend" cmd /k "cd /d "%PROJECT_ROOT%frontend" && npm run dev"

echo.
echo [4/4] Startup complete!
echo ============================================================
echo.
echo Backend service: http://localhost:8000
echo Frontend service: http://localhost:5173
echo.
echo Tips:
echo   - Backend and frontend windows opened separately
echo   - Close either window to stop that service
echo   - Press Ctrl+C to stop service
echo.
echo ============================================================
echo.

pause

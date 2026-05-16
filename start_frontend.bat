@echo off
REM Start Frontend Service Script

setlocal enabledelayedexpansion

echo.
echo ============================================================
echo   Starting Frontend Service
echo ============================================================
echo.

REM Get script directory
set SCRIPT_DIR=%~dp0
set FRONTEND_DIR=%SCRIPT_DIR%frontend

echo [1/2] Checking frontend directory...
if not exist "%FRONTEND_DIR%" (
    echo [ERROR] Frontend directory not found: %FRONTEND_DIR%
    pause
    exit /b 1
)
echo [OK] Frontend directory: %FRONTEND_DIR%

echo.
echo [2/2] Starting Vite dev server...
echo.
echo Frontend service starting...
echo Access URL: http://localhost:5173
echo.
echo Press Ctrl+C to stop service
echo.

cd /d "%FRONTEND_DIR%"
npm run dev

pause

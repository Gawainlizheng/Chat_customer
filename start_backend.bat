@echo off
REM Start Backend Service Script

setlocal enabledelayedexpansion

echo.
echo ============================================================
echo   Starting Backend Service
echo ============================================================
echo.

REM Get script directory
set SCRIPT_DIR=%~dp0
set BACKEND_DIR=%SCRIPT_DIR%backend

echo [1/3] Checking backend directory...
if not exist "%BACKEND_DIR%" (
    echo [ERROR] Backend directory not found: %BACKEND_DIR%
    pause
    exit /b 1
)
echo [OK] Backend directory: %BACKEND_DIR%

echo.
echo [2/3] Clearing Python cache...
cd /d "%BACKEND_DIR%"
call venv\Scripts\activate.bat
for /d /r . %%d in (__pycache__) do @if exist "%%d" rd /s /q "%%d"
echo [OK] Cache cleared

echo.
echo [3/3] Starting Uvicorn service...
echo.
echo Backend service starting...
echo Access URL: http://localhost:8000
echo API Docs: http://localhost:8000/docs
echo.
echo Press Ctrl+C to stop service
echo.

python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

pause

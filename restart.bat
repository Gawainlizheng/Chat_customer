@echo off
REM ============================================================
REM 重启所有服务脚本
REM ============================================================

echo.
echo ============================================================
echo   重启所有服务
echo ============================================================
echo.

REM 获取脚本所在目录
set SCRIPT_DIR=%~dp0

echo [1/3] 停止现有服务...
taskkill /F /IM python.exe /T 2>nul
taskkill /F /IM node.exe /T 2>nul
timeout /t 2 /nobreak

echo.
echo [2/3] 启动后端服务...
start "AI客服-后端" cmd /k "cd /d "%SCRIPT_DIR%backend" && python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload"
timeout /t 3 /nobreak

echo.
echo [3/3] 启动前台服务...
start "AI客服-前台" cmd /k "cd /d "%SCRIPT_DIR%frontend" && npm run dev"

echo.
echo ============================================================
echo   服务已重启
echo ============================================================
echo.
echo 后端服务: http://localhost:8000
echo 前台服务: http://localhost:5173
echo.
echo 提示：
echo   - 后端窗口和前台窗口已分别打开
echo   - 关闭任一窗口可停止对应服务
echo   - 按 Ctrl+C 可停止服务
echo.
echo ============================================================
echo.

pause

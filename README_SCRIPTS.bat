@echo off
REM ============================================================
REM 快速参考 - 显示所有可用脚本
REM ============================================================

cls
echo.
echo ============================================================
echo   AI 客服系统 - Windows 脚本快速参考
echo ============================================================
echo.
echo 项目位置: %~dp0
echo.
echo 可用脚本:
echo.
echo   1. start.bat
echo      功能: 启动所有服务（后端 + 前台）
echo      用法: 双击运行
echo      结果: 打开两个命令窗口
echo.
echo   2. start_backend.bat
echo      功能: 仅启动后端服务
echo      用法: 双击运行
echo      地址: http://localhost:8000
echo.
echo   3. start_frontend.bat
echo      功能: 仅启动前台服务
echo      用法: 双击运行
echo      地址: http://localhost:5173
echo.
echo   4. restart.bat
echo      功能: 重启所有服务
echo      用法: 双击运行
echo      说明: 停止后重新启动
echo.
echo   5. stop.bat
echo      功能: 停止所有服务
echo      用法: 双击运行
echo      说明: 停止后端和前台
echo.
echo ============================================================
echo   快速启动
echo ============================================================
echo.
echo 推荐: 双击 start.bat 一键启动所有服务
echo.
echo 访问地址:
echo   - 前台: http://localhost:5173
echo   - 后端: http://localhost:8000
echo   - 文档: http://localhost:8000/docs
echo.
echo ============================================================
echo.

pause

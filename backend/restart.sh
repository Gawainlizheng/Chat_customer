#!/bin/bash
# 重启后端服务脚本

echo "=========================================="
echo "重启后端服务"
echo "=========================================="

cd "D:\Gawain\Project\AI-claudeCode\Chat_customer\backend"

# 杀死现有的 Python 进程
echo "[1/3] 停止现有服务..."
pkill -f "uvicorn" || true
sleep 2

# 清除 Python 缓存
echo "[2/3] 清除缓存..."
find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
find . -type f -name "*.pyc" -delete 2>/dev/null || true

# 启动新服务
echo "[3/3] 启动新服务..."
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload

echo "=========================================="
echo "服务已启动"
echo "=========================================="

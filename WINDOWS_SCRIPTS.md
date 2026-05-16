# Windows 启动脚本使用指南

## 📁 脚本文件

项目根目录下有以下脚本文件：

| 脚本文件 | 功能 | 说明 |
|---------|------|------|
| `start.bat` | 启动所有服务 | 同时启动后端和前台 |
| `start_backend.bat` | 启动后端 | 仅启动后端服务 |
| `start_frontend.bat` | 启动前台 | 仅启动前台服务 |
| `restart.bat` | 重启所有服务 | 停止后重新启动 |
| `stop.bat` | 停止所有服务 | 停止后端和前台 |

## 🚀 快速开始

### 方式 1：一键启动所有服务（推荐）

双击 `start.bat` 文件：

```
D:\Gawain\Project\AI-claudeCode\Chat_customer\start.bat
```

这会自动打开两个命令窗口：
- **后端窗口**：运行 Uvicorn 服务（端口 8000）
- **前台窗口**：运行 Vite 开发服务器（端口 5173）

### 方式 2：分别启动

如果需要单独启动，可以分别双击：

1. **启动后端**
   ```
   双击 start_backend.bat
   ```
   后端服务将在 http://localhost:8000 运行

2. **启动前台**
   ```
   双击 start_frontend.bat
   ```
   前台服务将在 http://localhost:5173 运行

### 方式 3：重启服务

如果服务出现问题，双击 `restart.bat` 重启：

```
D:\Gawain\Project\AI-claudeCode\Chat_customer\restart.bat
```

这会：
1. 停止所有运行中的服务
2. 清除 Python 缓存
3. 重新启动后端和前台

## 🛑 停止服务

### 方式 1：关闭窗口

直接关闭命令窗口即可停止对应服务。

### 方式 2：使用脚本

双击 `stop.bat` 停止所有服务：

```
D:\Gawain\Project\AI-claudeCode\Chat_customer\stop.bat
```

### 方式 3：手动停止

在命令窗口中按 `Ctrl+C` 停止服务。

## 📋 访问地址

启动后，可以访问以下地址：

| 服务 | 地址 | 说明 |
|------|------|------|
| 前台应用 | http://localhost:5173 | AI 客服聊天界面 |
| 后端 API | http://localhost:8000 | 后端服务 |
| API 文档 | http://localhost:8000/docs | Swagger 文档 |
| API 文档 | http://localhost:8000/redoc | ReDoc 文档 |

## 🔧 常见问题

### Q1：启动后端时出现 "python: command not found"

**解决方案：**
- 确保已安装 Python 3.8+
- 将 Python 添加到系统 PATH
- 或者在命令窗口中使用完整路径：`C:\Python\python.exe -m uvicorn main:app`

### Q2：启动前台时出现 "npm: command not found"

**解决方案：**
- 确保已安装 Node.js 和 npm
- 将 npm 添加到系统 PATH
- 或者在 frontend 目录中运行：`npx vite`

### Q3：端口已被占用

**解决方案：**

后端端口被占用：
```bash
# 查找占用 8000 端口的进程
netstat -ano | findstr :8000

# 杀死进程（替换 PID）
taskkill /PID <PID> /F
```

前台端口被占用：
```bash
# 查找占用 5173 端口的进程
netstat -ano | findstr :5173

# 杀死进程（替换 PID）
taskkill /PID <PID> /F
```

### Q4：HuggingFace 模型加载失败

**解决方案：**
- 模型已缓存在本地，应该可以离线使用
- 如果还是失败，检查 `.env` 中的 `HF_ENDPOINT` 配置
- 运行 `python backend/check_model.py` 诊断

## 📝 脚本内容说明

### start.bat
```batch
- 检查项目结构
- 启动后端服务（新窗口）
- 启动前台服务（新窗口）
- 显示访问地址
```

### start_backend.bat
```batch
- 检查后端目录
- 清除 Python 缓存
- 启动 Uvicorn 服务
- 显示 API 文档地址
```

### start_frontend.bat
```batch
- 检查前台目录
- 启动 Vite 开发服务器
- 显示访问地址
```

### restart.bat
```batch
- 停止所有运行中的服务
- 等待 2 秒
- 启动后端服务（新窗口）
- 启动前台服务（新窗口）
```

### stop.bat
```batch
- 停止所有 Python 进程
- 停止所有 Node 进程
```

## 💡 建议

1. **创建快捷方式**
   - 右键 `start.bat` → 发送到 → 桌面（创建快捷方式）
   - 这样可以直接从桌面启动

2. **设置开机自启**
   - 将快捷方式放到 `C:\Users\<用户名>\AppData\Roaming\Microsoft\Windows\Start Menu\Programs\Startup`

3. **监控日志**
   - 后端日志在后端窗口显示
   - 前台日志在前台窗口显示
   - 遇到问题时查看日志进行诊断

4. **定期重启**
   - 如果服务运行时间过长，建议定期重启
   - 使用 `restart.bat` 可以快速重启

## 🎯 工作流程

```
1. 双击 start.bat
   ↓
2. 等待两个窗口打开（约 5 秒）
   ↓
3. 打开浏览器访问 http://localhost:5173
   ↓
4. 开始使用 AI 客服系统
   ↓
5. 完成后，关闭两个窗口或双击 stop.bat
```

## 📞 获取帮助

如果遇到问题：

1. 查看命令窗口中的错误信息
2. 运行 `python backend/check_model.py` 诊断
3. 检查 `.env` 配置文件
4. 查看项目文档或日志文件

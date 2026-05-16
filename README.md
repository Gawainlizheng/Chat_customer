# 淘宝 AI 智能客服系统

基于 **FastAPI + React + RAG** 的淘宝风格智能客服，支持流式输出、多轮对话、知识库检索。

---

## 项目结构

```
├── backend/
│   ├── main.py                    # FastAPI 入口
│   ├── config.py                  # 全局配置（读取 .env）
│   ├── requirements.txt
│   ├── .env.example               # 环境变量示例
│   ├── routers/
│   │   ├── chat.py                # 聊天接口（SSE 流式）
│   │   └── knowledge.py           # 知识库管理接口
│   ├── services/
│   │   ├── llm_service.py         # LLM 封装（DeepSeek/OpenAI/Claude）
│   │   ├── rag_service.py         # RAG 检索（LangChain + ChromaDB）
│   │   └── prompt_service.py      # 客服提示词管理
│   ├── models/
│   │   └── schemas.py             # Pydantic v2 数据模型
│   └── utils/
│       └── file_processor.py      # PDF/TXT/Excel 文本提取
│
└── frontend/
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── main.jsx
        ├── App.jsx                # 根组件 + SSE 流式接收
        ├── components/
        │   ├── ChatWindow.jsx     # 消息列表
        │   ├── MessageBubble.jsx  # 单条消息气泡
        │   ├── InputBar.jsx       # 输入框
        │   └── KnowledgePanel.jsx # 知识库管理面板
        └── styles/
            └── chat.css           # 淘宝风格样式
```

---

## 功能介绍

### 后端功能（FastAPI）

#### 聊天服务
- **流式对话**：使用 SSE（Server-Sent Events）实现实时流式输出，用户可实时看到 AI 生成的回复
- **多轮对话**：支持会话管理，维护对话历史上下文
- **RAG 检索增强**：自动从知识库检索相关信息，注入到 LLM 提示词中
- **LLM 切换**：支持 DeepSeek、OpenAI、Claude 等多个 LLM 提供商，一行配置切换
- **欢迎语生成**：根据店铺名称和客服昵称动态生成个性化欢迎语

#### 知识库管理
- **多格式支持**：支持上传 PDF、TXT、MD、Excel、CSV 等文件
- **智能分块**：使用 RecursiveCharacterTextSplitter 对文本进行中文友好的分块
- **向量化存储**：使用 sentence-transformers 生成文本向量，存储到 ChromaDB
- **语义检索**：支持按相似度检索相关知识片段，支持按文档 ID 过滤
- **文档管理**：支持查看、删除、备份、导出知识库数据
- **检索测试**：提供测试接口，可验证知识库检索效果

#### 性能优化
- **模型缓存**：嵌入模型使用单例模式，首次加载后永久缓存，避免重复初始化
- **本地离线**：嵌入模型和向量库都在本地运行，无需调用外部 API
- **持久化存储**：ChromaDB 数据持久化到磁盘，重启后自动加载

### 前端功能（React + Vite）

#### 聊天界面
- **淘宝风格 UI**：橙色主题，符合淘宝品牌风格
- **实时消息流**：使用 EventSource 接收 SSE 流，实时显示 AI 回复
- **消息气泡**：区分用户消息和 AI 消息，支持展开/收起长文本
- **会话管理**：支持清空聊天历史，每个会话独立存储
- **响应式设计**：适配桌面和移动设备

#### 知识库面板
- **文件上传**：拖拽或点击上传知识库文件，支持进度提示
- **统计信息**：实时显示文档数、片段数、存储大小
- **文档列表**：按文件类型显示图标，支持查看上传时间和片段数
- **片段管理**：支持查看、搜索、删除单个知识片段
- **检索测试**：输入问题测试知识库检索效果，查看匹配的片段
- **数据备份**：支持备份和导出 ChromaDB 数据为 JSON

#### 用户体验
- **实时反馈**：上传、删除等操作有成功/失败提示
- **搜索功能**：支持在片段列表中按内容或文件名搜索
- **展开/收起**：长文本片段支持展开查看完整内容
- **工具栏**：快速访问备份、导出、刷新等功能

---

## 快速开始

### 方式一：一键启动（推荐）

Windows 用户直接运行：

```bash
start.bat
```

这会自动在两个独立窗口中启动后端和前端。

### 方式二：手动启动

#### 1. 配置环境变量

```bash
cd backend
cp .env.example .env
# 编辑 .env，填入你的 API Key
```

`.env` 关键配置：

```env
LLM_PROVIDER=deepseek           # 选择: deepseek | openai | claude
DEEPSEEK_API_KEY=sk-xxx         # DeepSeek API Key
SHOP_NAME=我们的小店             # 店铺名称
AGENT_NAME=店小蜜               # 客服昵称
```

#### 2. 启动后端

```bash
cd backend
# 首次运行需要创建虚拟环境
python -m venv venv

# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 启动服务
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

> 首次运行时会下载嵌入模型（约 500MB），请耐心等待。

#### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

打开浏览器访问 http://localhost:5173

---

## 如何添加知识库

**方式一：通过界面上传（推荐）**

点击右上角「📚 知识库」→ 上传文件，支持：

- `PDF`：产品手册、物流说明、售后政策
- `TXT / MD`：FAQ 问答文本
- `Excel / CSV`：商品信息表（商品名/规格/价格/库存）、FAQ 表

**Excel 格式建议：**

| 问题           | 答案                                 |
| -------------- | ------------------------------------ |
| 发货多久到？   | 一般 3-5 个工作日，偏远地区 7 天左右 |
| 支持退换货吗？ | 支持 7 天无理由退换货                |

**方式二：API 上传**

```bash
curl -X POST http://localhost:8000/api/knowledge/upload \
  -F "file=@你的文件.pdf"
```

---

## 如何切换 LLM

修改 `.env` 中的 `LLM_PROVIDER`，无需改代码：

```env
# 切换到 Claude
LLM_PROVIDER=claude
ANTHROPIC_API_KEY=sk-ant-xxx

# 切换到 OpenAI
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-xxx
```

重启后端即生效。

---

## 主要接口

| 方法   | 路径                             | 说明            |
| ------ | -------------------------------- | --------------- |
| POST   | `/api/chat`                      | 流式聊天（SSE） |
| GET    | `/api/chat/welcome`              | 获取欢迎语      |
| DELETE | `/api/chat/history/{session_id}` | 清空会话历史    |
| POST   | `/api/knowledge/upload`          | 上传知识库文件  |
| GET    | `/api/knowledge/list`            | 文档列表        |
| DELETE | `/api/knowledge/{doc_id}`        | 删除文档        |
| POST   | `/api/knowledge/retrieve/test`   | 测试检索效果    |

API 文档：http://localhost:8000/docs

---

## 后续扩展计划

| 功能           | 代码位置                                            | 说明                                     |
| -------------- | --------------------------------------------------- | ---------------------------------------- |
| 接入千牛 RPA   | `routers/chat.py` generate()                        | 把 yield token 替换为千牛 WebSocket 推送 |
| 多店铺支持     | `services/rag_service.py`                           | 按 shop_id 使用独立 ChromaDB collection  |
| 接淘宝商品 API | `routers/knowledge.py`                              | 新增 `/sync-products` 接口自动同步       |
| 情绪识别升级   | `services/prompt_service.py` get_emotion_keywords() | 替换为专用情感分类模型                   |
| 混合检索       | `services/rag_service.py` retrieve()                | BM25 + 向量双路召回                      |
| 消息持久化     | `routers/chat.py` \_conversations                   | 替换为 Redis                             |

---

## 技术栈

- **后端**：Python 3.10+ / FastAPI / Pydantic v2 / LangChain / ChromaDB
- **前端**：React 18 / Vite 5
- **LLM**：DeepSeek / Claude / OpenAI（可切换）
- **嵌入**：sentence-transformers（本地，无需 API）
- **向量库**：ChromaDB（本地持久化）

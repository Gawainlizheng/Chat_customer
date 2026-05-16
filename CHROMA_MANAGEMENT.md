# ChromaDB 知识库管理系统

## 📋 概述

前台知识库管理已升级为 **ChromaDB 知识库管理**，不再管理物理文件，而是直接管理 AI 使用的向量数据库内容。

## 🏗️ 系统架构

```
上传文件流程：
  用户上传 → 文件保存到 uploads/ → 提取文本 → 切分成 chunks → 向量化 → 存入 ChromaDB

AI 回答流程：
  用户提问 → 从 ChromaDB 检索相关片段 → 注入到 AI 提示词 → AI 生成回答

管理流程：
  前台界面 → 查看/搜索/删除 ChromaDB 中的片段 → 备份/导出数据
```

## 🎯 前台功能

### 1. 统计信息面板
- **文档数**：ChromaDB 中的文档总数
- **片段数**：所有文档的知识片段总数
- **大小**：ChromaDB 占用的磁盘空间

### 2. 文件上传
- 支持格式：PDF / TXT / MD / Excel / CSV
- 上传后自动切分、向量化、存入 ChromaDB
- 显示上传进度和结果

### 3. 文档管理
- **查看片段**：点击文档可展开查看其所有片段
- **删除文档**：删除整个文档的所有片段
- **文档信息**：显示文件名、片段数、上传时间

### 4. 片段管理
- **搜索片段**：按内容搜索片段
- **查看详情**：展开/收起片段内容
- **删除片段**：删除单个片段
- **片段信息**：显示索引、ID、元数据

### 5. 工具按钮
- **💾 备份**：备份 ChromaDB 数据（生成 zip 文件）
- **📥 导出**：导出为 JSON 格式（便于分析）
- **🔄 刷新**：刷新统计信息和片段列表

### 6. 检索测试
- 输入问题测试 ChromaDB 的检索效果
- 显示命中的相关片段
- 帮助调试和优化知识库

## 📁 文件结构

```
项目根目录/
├── uploads/                    ← 物理文件备份（可清理）
│   ├── file1.txt
│   ├── file2.pdf
│   └── ...
│
├── chroma_db/                  ← 真正的知识库（核心！）
│   └── customer_service_kb/
│       ├── data/
│       ├── index/
│       └── ...
│
├── chroma_backups/             ← 备份文件
│   ├── chroma_backup_20260503_181607.zip
│   └── ...
│
└── chroma_export.json          ← 导出的数据
```

## 🔌 后端 API

### 查询接口

```bash
# 获取 ChromaDB 统计信息
GET /api/knowledge/chroma/stats

# 获取所有片段
GET /api/knowledge/chroma/chunks

# 获取指定文档的片段
GET /api/knowledge/chroma/chunks?doc_id=xxx
```

### 删除接口

```bash
# 删除单个片段
DELETE /api/knowledge/chroma/chunk/{chunk_id}

# 删除整个文档的所有片段
DELETE /api/knowledge/chroma/document/{doc_id}
```

### 备份和导出

```bash
# 备份 ChromaDB
POST /api/knowledge/chroma/backup

# 导出为 JSON
POST /api/knowledge/chroma/export
```

## 🛠️ 后端管理工具

### Python 脚本使用

```python
from utils.chroma_manager import ChromaManager
from config import settings

# 初始化
manager = ChromaManager(
    chroma_persist_dir=settings.CHROMA_PERSIST_DIR,
    collection_name=settings.CHROMA_COLLECTION_NAME,
)

# 查看统计
stats = manager.get_statistics()
print(f"总片段数: {stats['total_chunks']}")

# 查看所有片段
chunks = manager.get_all_chunks()

# 按文档过滤
doc_chunks = manager.get_all_chunks(doc_id="doc-id-123")

# 删除单个片段
manager.delete_chunk("chunk-id-123")

# 删除整个文档
manager.delete_document("doc-id-123")

# 备份
backup_file = manager.backup()

# 恢复
manager.restore(backup_file)

# 导出为 JSON
export_file = manager.export_to_json()

# 获取目录大小
size = manager.get_chroma_dir_size()
```

## ⚠️ 重要提示

### 核心数据
- **ChromaDB 是核心**：`chroma_db/` 目录包含所有知识库数据
- **不要删除**：删除 `chroma_db/` 会导致所有知识丧失
- **定期备份**：使用备份功能定期保存数据

### 物理文件
- **uploads/ 可以清理**：这只是物理文件备份
- **不影响 AI 回答**：删除 uploads/ 中的文件不会影响 AI 的回答
- **用途**：仅用于后续重新处理或审计

### 数据安全
- 定期备份 ChromaDB 数据
- 导出 JSON 用于数据分析和迁移
- 在生产环境中建议使用专业的向量数据库（如 Milvus、Qdrant）

## 📊 数据流示例

### 上传文件
```
用户上传 "商品说明书.pdf"
  ↓
文件保存到 uploads/1376827a-41e1-4bfd-b657-f6e288b21f54.pdf
  ↓
提取文本：
  "本产品采用进口材料制造，防水等级 IP67..."
  ↓
切分成 50 个片段（每个 500 字符）
  ↓
向量化（转换为数学向量）
  ↓
存入 ChromaDB
  ↓
前台显示：
  - 文档数：1
  - 片段数：50
  - 大小：2.3 MB
```

### AI 回答
```
用户问：这个产品能在水里用吗？
  ↓
从 ChromaDB 检索相关片段：
  - 片段 1：本产品采用进口材料制造，防水等级 IP67，可在 1 米深水中使用 30 分钟
  - 片段 2：电池续航时间为 10 小时...
  ↓
注入到 AI 提示词
  ↓
AI 基于这些片段生成回答：
  "根据我们的知识库，这个产品防水等级为 IP67，可以在 1 米深水中使用 30 分钟。"
```

## 🔄 工作流程

### 日常管理
1. **上传新文件**：点击"+ 上传文件"
2. **查看片段**：点击文档展开查看片段
3. **搜索片段**：使用搜索框查找特定内容
4. **删除过期内容**：删除不需要的片段或文档
5. **测试检索**：使用检索测试验证知识库效果

### 定期维护
1. **备份数据**：每周点击"💾 备份"
2. **导出分析**：定期导出 JSON 进行数据分析
3. **清理文件**：删除 uploads/ 中的过期文件
4. **监控大小**：关注 ChromaDB 的磁盘占用

## 🚀 后续优化

- [ ] 支持批量删除
- [ ] 支持片段编辑
- [ ] 支持片段重新向量化
- [ ] 支持多个知识库（按店铺分离）
- [ ] 支持定时备份
- [ ] 支持版本管理
- [ ] 支持权限控制

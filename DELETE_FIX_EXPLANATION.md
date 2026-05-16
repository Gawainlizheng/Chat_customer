# 🔧 知识库文件删除问题修复说明

## 问题描述

删除知识库文件后，AI 的回答仍然包含已删除文件的内容。这是因为 ChromaDB 向量库中的数据没有被正确清除。

## 根本原因

在 `backend/services/rag_service.py` 的 `delete_document` 方法中，存在两个问题：

### 问题 1：ChromaDB 删除语法错误
**原代码（第 259 行）：**
```python
vs._collection.delete(where={"doc_id": doc_id})
```

**问题：** ChromaDB 的 `where` 过滤条件需要使用操作符语法，不能直接传递值。

**修复后：**
```python
vs._collection.delete(where={"doc_id": {"$eq": doc_id}})
```

### 问题 2：删除后未持久化到磁盘
ChromaDB 默认会缓存数据在内存中，删除操作后需要显式调用 `persist()` 方法将更改写入磁盘。

**修复后：**
```python
if hasattr(vs, 'persist'):
    vs.persist()
```

## 修复内容

已更新文件：`backend/services/rag_service.py`

### 修改前后对比

```python
# ❌ 修改前（有问题）
async def delete_document(self, doc_id: str) -> bool:
    try:
        vs = self._get_vectorstore()
        vs._collection.delete(where={"doc_id": doc_id})  # ← 语法错误
        
        if doc_id in self._doc_registry:
            del self._doc_registry[doc_id]
        
        logger.info(f"文档 {doc_id} 已从知识库删除")
        return True
    except Exception as e:
        logger.error(f"删除文档失败: {e}")
        return False

# ✅ 修改后（已修复）
async def delete_document(self, doc_id: str) -> bool:
    try:
        vs = self._get_vectorstore()
        vs._collection.delete(where={"doc_id": {"$eq": doc_id}})  # ← 正确的语法
        
        # 确保删除操作被持久化到磁盘
        if hasattr(vs, 'persist'):
            vs.persist()  # ← 新增：持久化到磁盘
        
        if doc_id in self._doc_registry:
            del self._doc_registry[doc_id]
        
        logger.info(f"文档 {doc_id} 已从知识库删除并持久化")
        return True
    except Exception as e:
        logger.error(f"删除文档失败: {e}")
        return False
```

## 如何验证修复

### 方式 1：手动测试

1. **启动后端**
   ```bash
   cd backend
   source venv/bin/activate  # Windows: venv\Scripts\activate
   uvicorn main:app --reload
   ```

2. **启动前端**
   ```bash
   cd frontend
   npm run dev
   ```

3. **测试流程**
   - 打开 http://localhost:5173
   - 点击右上角「📚 知识库」
   - 上传一个测试文件（如 FAQ.txt）
   - 在聊天框提问相关内容，验证 AI 能检索到该文件的内容
   - 删除该文件
   - 再次提问相同问题，验证 AI **不再** 返回已删除文件的内容

### 方式 2：查看日志

删除文件时，后端日志应该显示：
```
[INFO] 文档 xxx-xxx-xxx 已从知识库删除并持久化
```

如果看到错误日志，说明删除失败。

## 技术细节

### ChromaDB 的 where 语法

ChromaDB 使用 MongoDB 风格的查询语法：

```python
# ❌ 错误：直接传值
where={"doc_id": "123"}

# ✅ 正确：使用操作符
where={"doc_id": {"$eq": "123"}}

# 其他操作符示例
where={"chunks_count": {"$gt": 10}}      # 大于
where={"filename": {"$regex": ".*pdf"}}  # 正则匹配
```

### ChromaDB 的持久化机制

- **内存缓存**：删除操作首先在内存中执行
- **磁盘持久化**：需要调用 `persist()` 方法才能写入磁盘
- **重启后恢复**：下次启动时，ChromaDB 会从磁盘加载数据

如果不调用 `persist()`，重启后端后，已删除的数据会重新出现。

## 相关文件

- 修复文件：`backend/services/rag_service.py`（第 254-271 行）
- 调用方：`backend/routers/knowledge.py`（第 125-131 行）
- 前端调用：`frontend/src/components/KnowledgePanel.jsx`（第 62-70 行）

## 后续建议

1. **添加单元测试**
   ```python
   # 建议添加测试用例
   async def test_delete_document():
       # 1. 上传文件
       # 2. 验证能检索到
       # 3. 删除文件
       # 4. 验证无法检索到
       # 5. 重启后端
       # 6. 验证仍然无法检索到
   ```

2. **改进错误处理**
   - 添加更详细的错误日志
   - 返回删除前后的文档数量对比

3. **性能优化**
   - 考虑批量删除接口
   - 添加删除确认机制（防止误删）

## 测试清单

- [ ] 删除单个文件后，AI 不再返回该文件内容
- [ ] 删除文件后，文件列表中该文件消失
- [ ] 重启后端后，已删除的文件仍然不出现
- [ ] 删除不存在的文件不会报错
- [ ] 删除文件时显示正确的日志信息

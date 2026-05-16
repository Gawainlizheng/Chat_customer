# 📁 文件管理功能完整升级

## 问题

用户反馈：
- 点击"清空"按钮只清空了聊天记录，不是清空上传的文件
- `uploads` 文件夹中仍然有历史上传的文件
- 需要能够查看和删除已上传的文件

## 解决方案

我已经为你完整升级了文件管理功能，现在支持：

### ✅ 新增功能

1. **查看已上传文件列表**
   - 显示所有已上传的文件
   - 显示文件类型、上传时间、知识片段数

2. **统计信息面板**
   - 显示文件总数
   - 显示知识片段总数

3. **完整删除功能**
   - 删除向量库中的数据
   - 删除 `uploads` 文件夹中的物理文件
   - 删除内存中的元数据

## 修改内容

### 1. 后端修改

#### 文件：`backend/services/rag_service.py`

**修改 1：记录文件路径**
```python
# 在 add_document 方法中添加
self._doc_registry[doc_id] = {
    "filename": filename,
    "upload_time": upload_time,
    "chunks_count": len(chunks),
    "source_type": self._infer_source_type(filename),
    "file_path": file_path,  # ✅ 新增：记录物理文件路径
}
```

**修改 2：改进删除方法**
```python
async def delete_document(self, doc_id: str, file_path: str = None) -> bool:
    """
    从向量库中删除指定文档的所有切片，并删除物理文件
    """
    try:
        vs = self._get_vectorstore()
        # 删除向量库中的数据
        vs._collection.delete(where={"doc_id": {"$eq": doc_id}})
        
        # 持久化到磁盘
        if hasattr(vs, 'persist'):
            vs.persist()
        
        # ✅ 新增：删除物理文件
        if file_path:
            try:
                file_path_obj = Path(file_path)
                if file_path_obj.exists():
                    file_path_obj.unlink()
                    logger.info(f"物理文件已删除: {file_path}")
            except Exception as e:
                logger.warning(f"删除物理文件失败: {e}")
        
        if doc_id in self._doc_registry:
            del self._doc_registry[doc_id]
        
        logger.info(f"文档 {doc_id} 已从知识库删除并持久化")
        return True
    except Exception as e:
        logger.error(f"删除文档失败: {e}")
        return False
```

#### 文件：`backend/routers/knowledge.py`

**修改：传递文件路径给删除方法**
```python
@router.delete("/{doc_id}")
async def delete_knowledge(doc_id: str):
    """删除指定文档及其所有向量切片和物理文件"""
    # 获取文档信息以获取文件路径
    docs = rag_service.list_documents()
    file_path = None
    for doc in docs:
        if doc["doc_id"] == doc_id:
            file_path = doc.get("file_path")
            break

    success = await rag_service.delete_document(doc_id, file_path)
    if not success:
        raise HTTPException(status_code=500, detail="删除失败，请重试")
    return {"success": True, "message": f"文档 {doc_id} 已删除"}
```

### 2. 前端修改

#### 文件：`frontend/src/components/KnowledgePanel.jsx`

**新增：统计信息**
```jsx
// 计算总大小（知识片段数）
const size = (data.documents || []).reduce((sum, doc) => {
  return sum + (doc.chunks_count || 0)
}, 0)
setTotalSize(size)

// 在 UI 中显示
<div className="kb-stats">
  <div className="kb-stat-item">
    <span className="kb-stat-label">文件数</span>
    <span className="kb-stat-value">{docs.length}</span>
  </div>
  <div className="kb-stat-item">
    <span className="kb-stat-label">知识片段</span>
    <span className="kb-stat-value">{totalSize}</span>
  </div>
</div>
```

#### 文件：`frontend/src/styles/chat.css`

**新增：统计样式**
```css
.kb-stats {
  display: flex;
  gap: 12px;
  background: #FFF3EE;
  border-radius: 8px;
  padding: 12px;
  margin-bottom: 8px;
}

.kb-stat-item {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
}

.kb-stat-label {
  font-size: 11px;
  color: #888;
}

.kb-stat-value {
  font-size: 18px;
  font-weight: 700;
  color: #FF4400;
}
```

## 工作流程

```
用户删除文件
  ↓
前端调用 DELETE /api/knowledge/{doc_id}
  ↓
后端获取文件路径
  ↓
调用 rag_service.delete_document(doc_id, file_path)
  ↓
删除向量库中的数据
  ↓
调用 persist() 持久化
  ↓
删除 uploads 文件夹中的物理文件
  ↓
从内存注册表删除
  ↓
返回成功响应
  ↓
前端刷新文件列表
  ↓
用户看到文件已完全删除
```

## 使用说明

### 查看已上传文件

1. 点击右上角「📚 知识库」按钮
2. 侧边栏会显示：
   - **统计信息**：文件数、知识片段数
   - **已上传文档**：所有文件列表

### 删除文件

1. 在文件列表中找到要删除的文件
2. 点击文件右侧的 🗑 按钮
3. 确认删除
4. 文件会被完全删除：
   - ✅ 从向量库中删除
   - ✅ 从 `uploads` 文件夹中删除
   - ✅ 从内存中删除

### 验证删除效果

删除文件后：
1. 文件从列表中消失
2. 统计信息更新（文件数减少）
3. AI 不再返回该文件的内容
4. `uploads` 文件夹中的物理文件被删除

## 测试步骤

```bash
# 1. 启动后端
cd backend
source venv/bin/activate
uvicorn main:app --reload

# 2. 启动前端
cd frontend
npm run dev

# 3. 打开浏览器
# http://localhost:5173
```

**测试流程**：
1. 点击「📚 知识库」
2. 上传一个测试文件（如 FAQ.txt）
3. 观察统计信息（文件数 +1）
4. 在聊天框提问相关内容，验证 AI 能检索到
5. 删除该文件
6. 观察统计信息（文件数 -1）
7. 再次提问，验证 AI 不再返回该文件内容
8. 检查 `uploads` 文件夹，验证物理文件已删除

## 文件清单

| 文件 | 修改内容 |
|------|---------|
| `backend/services/rag_service.py` | 记录文件路径、改进删除方法 |
| `backend/routers/knowledge.py` | 传递文件路径给删除方法 |
| `frontend/src/components/KnowledgePanel.jsx` | 添加统计信息 |
| `frontend/src/styles/chat.css` | 添加统计样式 |

## 后续改进建议

- [ ] 添加批量删除功能
- [ ] 添加文件搜索/筛选
- [ ] 显示文件大小
- [ ] 添加文件预览
- [ ] 实现软删除（可恢复）
- [ ] 添加删除日志审计

## 常见问题

**Q: 删除文件后，uploads 文件夹中的文件还在？**
A: 检查后端日志，查看是否有"删除物理文件失败"的错误。可能是权限问题或文件被占用。

**Q: 统计信息不更新？**
A: 刷新页面或重新打开知识库面板。

**Q: 删除后重启，文件又出现了？**
A: 这说明 `persist()` 没有被调用。确保已应用本修复。

---

**升级完成！** 现在你可以完整地管理知识库文件了。🎉

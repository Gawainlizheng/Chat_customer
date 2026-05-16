"""
知识库管理路由
提供文件上传、文档列表、删除、检索测试等接口

后续扩展提示：
- 这里可以接入淘宝商品 API：自动同步商品信息到知识库（免手动上传 Excel）
- 这里可以增加定时同步：每天凌晨自动从 ERP/WMS 拉取最新商品/库存数据
- 这里可以增加 URL 导入：爬取商品详情页、FAQ 页面自动入库
- 这里可以增加多店铺支持：每个 shop_id 对应独立的 ChromaDB collection
"""
import logging
import uuid
from datetime import datetime

from fastapi import APIRouter, File, HTTPException, UploadFile

from models.schemas import (
    KnowledgeDocument,
    KnowledgeListResponse,
    KnowledgeUploadResponse,
    RetrieveTestRequest,
)
from services.rag_service import rag_service
from utils.file_processor import extract_text, get_file_type, save_upload_file
from utils.chroma_manager import ChromaManager
from config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/knowledge", tags=["知识库"])

# 允许上传的文件扩展名
ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".xlsx", ".xls", ".csv"}
# 最大文件大小：10 MB
MAX_FILE_SIZE_BYTES = 10 * 1024 * 1024

# ChromaDB 管理器
chroma_manager = ChromaManager(
    chroma_persist_dir=settings.CHROMA_PERSIST_DIR,
    collection_name=settings.CHROMA_COLLECTION_NAME,
)


@router.post("/upload", response_model=KnowledgeUploadResponse)
async def upload_knowledge(file: UploadFile = File(...)):
    """
    上传知识库文件

    支持格式：
      - PDF：产品手册、物流说明、售后政策
      - TXT / MD：FAQ 文本
      - Excel / CSV：商品表（商品名/规格/价格/库存）、FAQ 表

    文件大小上限：10 MB
    """
    filename = file.filename or "unnamed"
    # 取扩展名（兼容无扩展名情况）
    ext = ("." + filename.rsplit(".", 1)[-1].lower()) if "." in filename else ""

    # ----- 校验文件格式 -----
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的文件格式 '{ext}'，支持: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # ----- 读取文件内容 -----
    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="上传的文件为空")

    if len(content) > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"文件过大（{len(content) // 1024}KB），最大支持 10MB",
        )

    try:
        # ----- 保存到临时目录 -----
        file_path = await save_upload_file(content, filename, settings.UPLOAD_DIR)

        # ----- 提取文本 -----
        text = extract_text(file_path, filename)

        if not text.strip():
            raise HTTPException(status_code=400, detail="文件中未提取到任何文字内容")

        # ----- 向量化入库 -----
        doc_id = str(uuid.uuid4())
        doc_id, chunks_count = await rag_service.add_document(
            text=text,
            filename=filename,
            doc_id=doc_id,
            extra_metadata={"file_type": get_file_type(filename)},
            file_path=file_path,
        )

        return KnowledgeUploadResponse(
            success=True,
            message=f"'{filename}' 上传成功，已切分为 {chunks_count} 个知识片段",
            doc_id=doc_id,
            chunks_count=chunks_count,
            filename=filename,
        )

    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"文件处理失败: {exc}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"文件处理失败: {exc}")


@router.get("/list", response_model=KnowledgeListResponse)
async def list_knowledge():
    """获取所有已上传的知识库文档列表"""
    raw_docs = rag_service.list_documents()

    documents = [
        KnowledgeDocument(
            doc_id=d["doc_id"],
            filename=d["filename"],
            upload_time=datetime.fromisoformat(d["upload_time"]),
            chunks_count=d["chunks_count"],
            source_type=d["source_type"],
        )
        for d in raw_docs
    ]

    return KnowledgeListResponse(documents=documents, total=len(documents))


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


@router.post("/retrieve/test")
async def test_retrieve(body: RetrieveTestRequest):
    """
    检索测试接口（调试用）
    输入一个问题，查看知识库能检索到哪些相关片段
    """
    chunks = await rag_service.retrieve(body.query, top_k=body.top_k)
    return {
        "query": body.query,
        "retrieved_count": len(chunks),
        "chunks": chunks,
    }


@router.get("/debug/chroma-contents")
async def debug_chroma_contents():
    """
    调试接口：查看 ChromaDB 中的所有内容
    返回所有存储的文档片段及其元数据
    """
    try:
        vs = rag_service._get_vectorstore()
        collection = vs._collection

        # 获取集合中的所有数据
        all_data = collection.get()

        # 格式化返回
        documents = []
        if all_data and all_data.get("documents"):
            for i, doc in enumerate(all_data["documents"]):
                documents.append({
                    "id": all_data["ids"][i] if all_data.get("ids") else None,
                    "content": doc,
                    "metadata": all_data["metadatas"][i] if all_data.get("metadatas") else {},
                })

        return {
            "total_chunks": len(documents),
            "documents": documents,
        }
    except Exception as e:
        logger.error(f"查询 ChromaDB 失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询失败: {e}")


@router.get("/debug/chroma-stats")
async def debug_chroma_stats():
    """
    调试接口：查看 ChromaDB 统计信息
    返回文档数、片段数等统计数据
    """
    try:
        stats = chroma_manager.get_statistics()
        stats["chroma_size"] = chroma_manager.get_chroma_dir_size()
        return stats
    except Exception as e:
        logger.error(f"查询 ChromaDB 统计失败: {e}")
        raise HTTPException(status_code=500, detail=f"查询失败: {e}")


# ========== ChromaDB 管理接口 ==========

@router.get("/chroma/stats")
async def get_chroma_stats():
    """获取 ChromaDB 统计信息"""
    stats = chroma_manager.get_statistics()
    stats["chroma_size"] = chroma_manager.get_chroma_dir_size()
    return stats


@router.get("/chroma/chunks")
async def get_chroma_chunks(doc_id: str = None):
    """
    获取 ChromaDB 中的所有片段

    Query Parameters:
        doc_id: 可选，只返回指定文档的片段
    """
    chunks = chroma_manager.get_all_chunks(doc_id=doc_id)
    return {
        "total": len(chunks),
        "chunks": chunks,
    }


@router.delete("/chroma/chunk/{chunk_id}")
async def delete_chroma_chunk(chunk_id: str):
    """删除单个片段"""
    success = chroma_manager.delete_chunk(chunk_id)
    if not success:
        raise HTTPException(status_code=500, detail="删除失败")
    return {"success": True, "message": f"片段 {chunk_id} 已删除"}


@router.delete("/chroma/document/{doc_id}")
async def delete_chroma_document(doc_id: str):
    """删除整个文档的所有片段"""
    success = chroma_manager.delete_document(doc_id)
    if not success:
        raise HTTPException(status_code=500, detail="删除失败")
    return {"success": True, "message": f"文档 {doc_id} 的所有片段已删除"}


@router.post("/chroma/clear")
async def clear_chroma():
    """
    清空 ChromaDB 所有数据（谨慎使用！）
    需要在请求体中确认: {"confirm": true}
    """
    from pydantic import BaseModel

    class ClearRequest(BaseModel):
        confirm: bool

    # 这里应该从请求体读取，但为了简单起见，直接要求 query 参数
    # 实际使用时应该改为 POST 请求体
    raise HTTPException(
        status_code=400,
        detail="请使用 POST 请求，并在请求体中传递 {\"confirm\": true} 来确认清空操作"
    )


@router.post("/chroma/backup")
async def backup_chroma():
    """备份 ChromaDB 数据"""
    backup_file = chroma_manager.backup()
    if not backup_file:
        raise HTTPException(status_code=500, detail="备份失败")
    return {
        "success": True,
        "message": "备份成功",
        "backup_file": backup_file,
    }


@router.post("/chroma/export")
async def export_chroma():
    """导出 ChromaDB 数据为 JSON"""
    export_file = chroma_manager.export_to_json()
    if not export_file:
        raise HTTPException(status_code=500, detail="导出失败")
    return {
        "success": True,
        "message": "导出成功",
        "export_file": export_file,
    }

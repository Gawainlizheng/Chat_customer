"""
数据模型定义模块
使用 Pydantic v2 定义所有请求/响应的数据结构
保证接口契约清晰，方便后续对接千牛、淘宝 OpenAPI 等平台
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Literal
from datetime import datetime
import uuid


class Message(BaseModel):
    """单条消息"""
    role: Literal["user", "assistant", "system"] = "user"
    content: str = Field(..., min_length=1, description="消息内容")


class ChatRequest(BaseModel):
    """
    聊天请求体
    前端每次发送消息时携带 session_id，后端据此维护多轮对话历史
    """
    message: str = Field(..., min_length=1, max_length=2000, description="用户输入的消息")
    session_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()),
        description="会话 ID，前端首次可不传（自动生成），之后每次带上同一个 ID"
    )
    use_rag: bool = Field(default=True, description="是否启用知识库检索增强")

    # 后续扩展：多店铺场景下，前端传入 shop_id，后端按店铺加载不同知识库和提示词
    # shop_id: Optional[str] = None

    # 后续扩展：来源渠道标记（千牛/H5/小程序等），用于数据分析和差异化回复
    # source_channel: Optional[str] = None


class ChatResponse(BaseModel):
    """聊天响应体（非流式场景或测试时使用）"""
    content: str = Field(..., description="AI 回复内容")
    session_id: str
    retrieved_docs: List[str] = Field(default=[], description="本次 RAG 检索到的知识片段")
    timestamp: datetime = Field(default_factory=datetime.now)


class StreamChunk(BaseModel):
    """
    SSE 流式输出的单个数据块
    done=True 时代表本次回复结束
    """
    content: str = Field(default="", description="本次推送的文本片段")
    done: bool = Field(default=False, description="是否已完成输出")
    session_id: Optional[str] = None
    error: Optional[str] = None


class KnowledgeUploadResponse(BaseModel):
    """知识库文件上传响应"""
    success: bool
    message: str
    doc_id: str = ""
    chunks_count: int = 0
    filename: str = ""


class KnowledgeDocument(BaseModel):
    """知识库文档元信息"""
    doc_id: str
    filename: str
    upload_time: datetime
    chunks_count: int
    source_type: str  # pdf | txt | excel


class KnowledgeListResponse(BaseModel):
    """知识库文档列表"""
    documents: List[KnowledgeDocument]
    total: int


class RetrieveTestRequest(BaseModel):
    """知识库检索测试请求"""
    query: str = Field(..., min_length=1, description="测试查询语句")
    top_k: int = Field(default=3, ge=1, le=10)


class HealthResponse(BaseModel):
    """健康检查响应"""
    status: str = "ok"
    version: str = "1.0.0"
    llm_provider: str = ""
    rag_enabled: bool = True

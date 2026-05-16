"""
FastAPI 应用主入口
淘宝 AI 智能客服系统后端 v1.0.0

启动命令:
    uvicorn main:app --reload --host 0.0.0.0 --port 8000
"""
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from models.schemas import HealthResponse
from routers import chat, knowledge

# -----------------------------------------------------------------------
# 日志配置
# -----------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# -----------------------------------------------------------------------
# 应用生命周期
# -----------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    """启动 / 关闭钩子"""
    # ---------- 启动 ----------
    logger.info("=" * 50)
    logger.info("  淘宝 AI 智能客服系统 启动中...")
    logger.info(f"  LLM 提供商  : {settings.LLM_PROVIDER}")
    logger.info(f"  向量数据库  : {settings.CHROMA_PERSIST_DIR}")
    logger.info(f"  嵌入模型    : {settings.EMBEDDING_MODEL}")
    logger.info(f"  店铺名称    : {settings.SHOP_NAME}")
    logger.info(f"  客服昵称    : {settings.AGENT_NAME}")
    logger.info("=" * 50)

    # 确保必要目录存在
    Path(settings.UPLOAD_DIR).mkdir(parents=True, exist_ok=True)
    Path(settings.CHROMA_PERSIST_DIR).mkdir(parents=True, exist_ok=True)

    logger.info("系统启动完成，等待请求...")

    yield

    # ---------- 关闭 ----------
    logger.info("系统正在关闭...")


# -----------------------------------------------------------------------
# FastAPI 实例
# -----------------------------------------------------------------------
app = FastAPI(
    title="淘宝 AI 智能客服系统",
    description=(
        "基于 RAG + LLM 的淘宝风格智能客服后端\n\n"
        "- 支持 DeepSeek / Claude / OpenAI 三种大模型一键切换\n"
        "- 支持 PDF / TXT / Excel 知识库上传与语义检索\n"
        "- 流式输出（SSE），前端实时显示打字效果\n"
        "- 多轮对话，基于 session_id 维护上下文\n"
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# -----------------------------------------------------------------------
# 中间件：CORS
# -----------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# -----------------------------------------------------------------------
# 路由注册
# -----------------------------------------------------------------------
app.include_router(chat.router, prefix="/api")
app.include_router(knowledge.router, prefix="/api")


# -----------------------------------------------------------------------
# 根路由 / 健康检查
# -----------------------------------------------------------------------
@app.get("/", response_model=HealthResponse, tags=["系统"])
async def root():
    """健康检查"""
    return HealthResponse(
        status="ok",
        version="1.0.0",
        llm_provider=settings.LLM_PROVIDER,
        rag_enabled=True,
    )


@app.get("/api/health", tags=["系统"])
async def health():
    """健康检查（给 Docker / K8s 探针用）"""
    return {"status": "ok", "llm": settings.LLM_PROVIDER}

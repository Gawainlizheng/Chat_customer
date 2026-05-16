"""
配置管理模块
使用 pydantic-settings 管理所有配置项，支持从 .env 文件读取
修改配置只需编辑 .env 文件，无需改动代码
"""
from pydantic_settings import BaseSettings
from typing import List, Literal
from functools import lru_cache


class Settings(BaseSettings):
    """
    全局配置类
    所有字段都可通过同名环境变量或 .env 文件覆盖
    """

    # ==================== LLM 配置 ====================
    # 支持一键切换: deepseek | openai | claude
    # 后续可在此添加: qwen(通义千问) | ernie(文心一言) | minimax | zhipu(智谱)
    LLM_PROVIDER: Literal["deepseek", "openai", "claude"] = "deepseek"

    # DeepSeek 配置（兼容 OpenAI 接口，性价比高，推荐客服场景首选）
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com/v1"
    DEEPSEEK_MODEL: str = "deepseek-chat"

    # Claude 配置（Anthropic，理解力强，适合复杂客诉处理）
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-4-6"

    # OpenAI 配置
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o"

    # ==================== RAG 配置 ====================
    # ChromaDB 向量数据库持久化目录（相对后端根目录）
    CHROMA_PERSIST_DIR: str = "./chroma_db"
    # ChromaDB 集合名（类似表名）
    CHROMA_COLLECTION_NAME: str = "customer_service_kb"
    # 嵌入模型：支持中文的多语言模型，本地运行无需 API Key
    # 后续可替换为: text-embedding-3-small (OpenAI) 或 BAAI/bge-small-zh-v1.5 (中文BGE)
    EMBEDDING_MODEL: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    # 嵌入模型本地缓存目录（下载一次后永久保存，避免重复下载）
    # 留空则使用 HuggingFace 默认缓存目录（~/.cache/huggingface/hub）
    EMBEDDING_CACHE_DIR: str = "./models_cache"
    # HuggingFace 镜像源（国内网络推荐使用，留空则使用官方源）
    # 国内可用镜像: https://hf-mirror.com
    # 新加坡/海外直连留空即可
    HF_ENDPOINT: str = ""
    # 每次检索返回的最大文档片段数
    RAG_TOP_K: int = 3
    # 文本切分大小（字符数）
    CHUNK_SIZE: int = 500
    # 相邻切片的重叠字符数（保留上下文连贯性）
    CHUNK_OVERLAP: int = 50

    # ==================== 应用配置 ====================
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    # 允许跨域的前端地址（生产环境改为真实域名）
    CORS_ORIGINS: List[str] = [
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ]
    # 单个会话保留的最大消息条数（防止 token 超限）
    MAX_HISTORY_MESSAGES: int = 20
    # 文件上传临时目录
    UPLOAD_DIR: str = "./uploads"

    # ==================== 客服角色配置 ====================
    # 店铺名称（出现在欢迎语、提示词中）
    SHOP_NAME: str = "我们的小店"
    # 客服昵称
    AGENT_NAME: str = "店小蜜"

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        # 忽略多余的环境变量，避免报错
        "extra": "ignore",
    }


@lru_cache()
def get_settings() -> Settings:
    """
    获取配置单例
    使用 lru_cache 确保整个应用生命周期内只初始化一次
    """
    return Settings()


# 全局配置实例，供其他模块直接导入使用
settings = get_settings()

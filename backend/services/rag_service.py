"""
RAG（检索增强生成）服务模块
使用 LangChain + ChromaDB 实现知识库的向量化存储与语义检索
支持文件格式：PDF / TXT / MD / Excel / CSV

后续扩展提示：
- 替换向量库：FAISS（完全离线）、Milvus/Qdrant（大规模生产）
- 替换嵌入模型：OpenAI text-embedding-3-small、百度 ernie-embedding、BAAI/bge-small-zh-v1.5
- 增加混合检索：BM25（关键词）+ 向量（语义）双路召回，提升准确率
- 增加 Reranker：用 cross-encoder 模型对召回结果重排序
- 增加多查询扩展：用 LLM 把用户问题改写为多个子查询，扩大召回范围
"""
import logging
import os
import uuid
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path

logger = logging.getLogger(__name__)


def _is_model_cached(cache_dir: str, model_name: str) -> bool:
    """
    检查嵌入模型是否已缓存到本地。
    HuggingFace 会把 'org/model' 存为 'models--org--model' 子目录，
    并在其中创建 snapshots 目录存放实际权重文件。
    """
    if not cache_dir:
        return False
    # 将 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
    # 转换为 'models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2'
    folder_name = "models--" + model_name.replace("/", "--")
    snapshots_path = Path(cache_dir) / folder_name / "snapshots"
    if not snapshots_path.exists():
        return False
    # snapshots 目录下至少有一个非空子目录才算缓存完整
    for snapshot in snapshots_path.iterdir():
        if snapshot.is_dir() and any(snapshot.iterdir()):
            return True
    return False


class RAGService:
    """
    RAG 服务类（单例使用）
    封装向量数据库的 增/删/查 操作
    使用懒加载，首次实际使用时才初始化嵌入模型（避免启动慢）
    """

    def __init__(self, config):
        self.config = config
        self._embeddings = None       # 嵌入模型（懒加载）
        self._vectorstore = None      # ChromaDB 向量库（懒加载）
        # 文档注册表：内存中记录已上传文档元数据
        # 生产环境建议持久化到 SQLite 或 PostgreSQL
        self._doc_registry: Dict[str, Dict] = {}

    # ------------------------------------------------------------------
    # 懒加载初始化
    # ------------------------------------------------------------------
    def _get_embeddings(self):
        """
        获取嵌入模型实例。
        - 若本地缓存目录已有模型，直接从本地加载（离线，秒级启动）
        - 若本地无缓存，从网络下载并保存到缓存目录（只需下载一次）
        - 通过 HF_ENDPOINT 配置镜像源，国内网络可设为 https://hf-mirror.com
        """
        if self._embeddings is not None:
            return self._embeddings

        try:
            from langchain_community.embeddings import HuggingFaceEmbeddings
        except ImportError:
            from langchain.embeddings import HuggingFaceEmbeddings

        model_name = self.config.EMBEDDING_MODEL
        cache_dir = self.config.EMBEDDING_CACHE_DIR or None
        hf_endpoint = self.config.HF_ENDPOINT

        # 设置镜像源环境变量（对 huggingface_hub 下载生效）
        if hf_endpoint:
            os.environ["HF_ENDPOINT"] = hf_endpoint
            logger.info(f"使用 HuggingFace 镜像源: {hf_endpoint}")
        else:
            # 清除镜像源环境变量，使用官方源
            os.environ.pop("HF_ENDPOINT", None)
            logger.info("使用 HuggingFace 官方源")

        # 确保缓存目录存在
        if cache_dir:
            Path(cache_dir).mkdir(parents=True, exist_ok=True)

        if _is_model_cached(cache_dir, model_name):
            logger.info(f"从本地缓存加载嵌入模型: {model_name}（目录: {cache_dir}）")
        else:
            logger.info(
                f"本地未找到嵌入模型缓存，开始下载: {model_name}\n"
                f"  缓存目录: {cache_dir or '~/.cache/huggingface/hub'}\n"
                f"  下载完成后将永久保存，下次启动无需重新下载"
            )

        try:
            self._embeddings = HuggingFaceEmbeddings(
                model_name=model_name,
                cache_folder=cache_dir,
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )
            logger.info("嵌入模型加载完成 ✓")
        except Exception as e:
            logger.error(f"嵌入模型加载失败: {e}")
            logger.warning("尝试使用离线模式...")
            # 强制使用本地缓存
            os.environ["HF_HUB_OFFLINE"] = "1"
            self._embeddings = HuggingFaceEmbeddings(
                model_name=model_name,
                cache_folder=cache_dir,
                model_kwargs={"device": "cpu"},
                encode_kwargs={"normalize_embeddings": True},
            )
            logger.info("嵌入模型已从本地缓存加载 ✓")

        return self._embeddings

    def _get_vectorstore(self):
        """
        获取 ChromaDB 向量库实例
        自动从磁盘加载已持久化的数据
        """
        if self._vectorstore is None:
            # 优先用 langchain-chroma 包，其次用 langchain_community
            try:
                from langchain_chroma import Chroma
            except ImportError:
                from langchain_community.vectorstores import Chroma

            logger.info(f"初始化 ChromaDB，持久化目录: {self.config.CHROMA_PERSIST_DIR}")
            self._vectorstore = Chroma(
                collection_name=self.config.CHROMA_COLLECTION_NAME,
                embedding_function=self._get_embeddings(),
                persist_directory=self.config.CHROMA_PERSIST_DIR,
            )
            logger.info("ChromaDB 初始化完成 ✓")
        return self._vectorstore

    # ------------------------------------------------------------------
    # 文档入库
    # ------------------------------------------------------------------
    async def add_document(
        self,
        text: str,
        filename: str,
        doc_id: str = None,
        extra_metadata: Dict = None,
        file_path: str = None,
    ) -> Tuple[str, int]:
        """
        将文本切分并向量化存入 ChromaDB

        Args:
            text:           提取出的纯文本
            filename:       原始文件名
            doc_id:         文档唯一 ID（不传则自动生成）
            extra_metadata: 额外元数据（如 file_type）
            file_path:      物理文件路径（用于后续删除）

        Returns:
            (doc_id, 切片数量)
        """
        from langchain_text_splitters import RecursiveCharacterTextSplitter
        from langchain_core.documents import Document

        if not doc_id:
            doc_id = str(uuid.uuid4())

        # 文本切分（中文友好的分隔符顺序）
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=self.config.CHUNK_SIZE,
            chunk_overlap=self.config.CHUNK_OVERLAP,
            separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
        )
        chunks = splitter.split_text(text)

        if not chunks:
            logger.warning(f"文档 '{filename}' 切分后为空，跳过入库")
            return doc_id, 0

        # 构造 LangChain Document 对象（带元数据）
        docs = []
        upload_time = datetime.now().isoformat()
        for i, chunk in enumerate(chunks):
            meta = {
                "doc_id": doc_id,
                "filename": filename,
                "chunk_index": i,
                "upload_time": upload_time,
            }
            if extra_metadata:
                meta.update(extra_metadata)
            docs.append(Document(page_content=chunk, metadata=meta))

        # 存入向量库
        vs = self._get_vectorstore()
        vs.add_documents(docs)

        # 更新内存注册表
        self._doc_registry[doc_id] = {
            "filename": filename,
            "upload_time": upload_time,
            "chunks_count": len(chunks),
            "source_type": self._infer_source_type(filename),
            "file_path": file_path,  # 新增：记录物理文件路径
        }

        logger.info(f"文档 '{filename}' 入库成功，{len(chunks)} 个切片，doc_id={doc_id}")
        return doc_id, len(chunks)

    # ------------------------------------------------------------------
    # 语义检索
    # ------------------------------------------------------------------
    async def retrieve(
        self,
        query: str,
        top_k: int = None,
        doc_id_filter: str = None,
    ) -> List[str]:
        """
        检索与 query 最相关的知识片段

        Args:
            query:         用户问题
            top_k:         返回片段数（默认用配置值）
            doc_id_filter: 限定只在某个文档内检索（可选）

        Returns:
            相关文本片段列表（已去重）

        # 后续优化提示：
        # 1. 混合检索：先用 BM25 关键词召回 top-20，再用向量模型重排，最终取 top-k
        # 2. 多查询扩展：用 LLM 把 query 改写成 3 个不同角度的子查询，合并去重后检索
        # 3. 相似度阈值过滤：只返回相似度 > 0.7 的结果，避免引入低质量噪音
        """
        try:
            vs = self._get_vectorstore()
            k = top_k or self.config.RAG_TOP_K

            filter_dict = {}
            if doc_id_filter:
                filter_dict = {"doc_id": doc_id_filter}

            if filter_dict:
                results = vs.similarity_search(query, k=k, filter=filter_dict)
            else:
                results = vs.similarity_search(query, k=k)

            # 去重（相同内容的切片可能被检索多次）
            seen = set()
            unique_chunks = []
            for doc in results:
                content = doc.page_content.strip()
                if content not in seen:
                    seen.add(content)
                    unique_chunks.append(content)

            return unique_chunks

        except Exception as e:
            logger.warning(f"RAG 检索失败（知识库可能为空）: {e}")
            return []

    # ------------------------------------------------------------------
    # 删除文档
    # ------------------------------------------------------------------
    async def delete_document(self, doc_id: str, file_path: str = None) -> bool:
        """
        从向量库中删除指定文档的所有切片，并删除物理文件

        Args:
            doc_id: 文档 ID
            file_path: 物理文件路径（可选，如果提供则删除该文件）
        """
        try:
            vs = self._get_vectorstore()
            # ChromaDB 支持按 metadata 字段批量删除
            # 使用 where 过滤条件删除所有 doc_id 匹配的文档
            vs._collection.delete(where={"doc_id": {"$eq": doc_id}})

            # 确保删除操作被持久化到磁盘
            if hasattr(vs, 'persist'):
                vs.persist()

            # 删除物理文件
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

    # ------------------------------------------------------------------
    # 查询文档列表
    # ------------------------------------------------------------------
    def list_documents(self) -> List[Dict]:
        """返回所有已上传文档的元数据列表"""
        return [
            {"doc_id": doc_id, **info}
            for doc_id, info in self._doc_registry.items()
        ]

    # ------------------------------------------------------------------
    # 辅助方法
    # ------------------------------------------------------------------
    def format_context(self, chunks: List[str]) -> str:
        """
        把检索到的片段格式化为可读的上下文字符串
        注入到 system prompt 的 {rag_context} 占位符
        """
        if not chunks:
            return ""
        return "\n".join(f"{i + 1}. {chunk}" for i, chunk in enumerate(chunks))

    def _infer_source_type(self, filename: str) -> str:
        """根据文件名推断来源类型"""
        ext = Path(filename).suffix.lower()
        return {
            ".pdf": "pdf",
            ".txt": "txt",
            ".md": "txt",
            ".xlsx": "excel",
            ".xls": "excel",
            ".csv": "excel",
        }.get(ext, "unknown")


# 全局单例
from config import settings
rag_service = RAGService(settings)

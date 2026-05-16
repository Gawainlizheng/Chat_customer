"""
ChromaDB 管理工具
提供查看、编辑、删除、备份、恢复等操作
"""
import json
import logging
import shutil
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional

logger = logging.getLogger(__name__)


class ChromaManager:
    """ChromaDB 管理类"""

    def __init__(self, chroma_persist_dir: str, collection_name: str):
        self.chroma_dir = Path(chroma_persist_dir)
        self.collection_name = collection_name

    # ========== 查询操作 ==========
    def get_all_chunks(self, doc_id: str = None) -> List[Dict]:
        """
        获取所有片段（可按 doc_id 过滤）

        Args:
            doc_id: 可选，只返回指定文档的片段

        Returns:
            片段列表
        """
        try:
            # Use singleton rag_service to avoid recreating embeddings
            from services.rag_service import rag_service
            vs = rag_service._get_vectorstore()

            all_data = vs._collection.get()

            chunks = []
            if all_data and all_data.get("documents"):
                for i, doc in enumerate(all_data["documents"]):
                    meta = all_data["metadatas"][i] if all_data.get("metadatas") else {}

                    # 按 doc_id 过滤
                    if doc_id and meta.get("doc_id") != doc_id:
                        continue

                    chunks.append({
                        "id": all_data["ids"][i] if all_data.get("ids") else None,
                        "content": doc,
                        "metadata": meta,
                    })

            return chunks
        except Exception as e:
            logger.error(f"获取片段失败: {e}")
            return []

    def get_statistics(self) -> Dict:
        """获取 ChromaDB 统计信息"""
        try:
            # Use singleton rag_service to avoid recreating embeddings
            from services.rag_service import rag_service
            vs = rag_service._get_vectorstore()

            all_data = vs._collection.get()

            # 统计信息
            total_chunks = len(all_data.get("documents", []))

            # 按 doc_id 分组
            doc_stats = {}
            if all_data.get("metadatas"):
                for meta in all_data["metadatas"]:
                    doc_id = meta.get("doc_id", "unknown")
                    if doc_id not in doc_stats:
                        doc_stats[doc_id] = {
                            "filename": meta.get("filename", "unknown"),
                            "chunks_count": 0,
                            "upload_time": meta.get("upload_time", "unknown"),
                            "source_type": meta.get("source_type", "unknown"),
                        }
                    doc_stats[doc_id]["chunks_count"] += 1

            return {
                "total_chunks": total_chunks,
                "total_documents": len(doc_stats),
                "documents": doc_stats,
                "chroma_dir": str(self.chroma_dir),
                "collection_name": self.collection_name,
            }
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {}

    # ========== 删除操作 ==========
    def delete_chunk(self, chunk_id: str) -> bool:
        """删除单个片段"""
        try:
            # Use singleton rag_service to avoid recreating embeddings
            from services.rag_service import rag_service
            vs = rag_service._get_vectorstore()

            vs._collection.delete(ids=[chunk_id])
            if hasattr(vs, 'persist'):
                vs.persist()

            logger.info(f"片段 {chunk_id} 已删除")
            return True
        except Exception as e:
            logger.error(f"删除片段失败: {e}")
            return False

    def delete_document(self, doc_id: str) -> bool:
        """删除整个文档的所有片段"""
        try:
            # Use singleton rag_service to avoid recreating embeddings
            from services.rag_service import rag_service
            vs = rag_service._get_vectorstore()

            vs._collection.delete(where={"doc_id": {"$eq": doc_id}})
            if hasattr(vs, 'persist'):
                vs.persist()

            logger.info(f"文档 {doc_id} 的所有片段已删除")
            return True
        except Exception as e:
            logger.error(f"删除文档失败: {e}")
            return False

    def clear_all(self) -> bool:
        """清空所有数据（谨慎使用！）"""
        try:
            # Use singleton rag_service to avoid recreating embeddings
            from services.rag_service import rag_service
            vs = rag_service._get_vectorstore()

            # 获取所有 ID 并删除
            all_data = vs._collection.get()
            if all_data.get("ids"):
                vs._collection.delete(ids=all_data["ids"])
                if hasattr(vs, 'persist'):
                    vs.persist()

            logger.warning("ChromaDB 已清空所有数据")
            return True
        except Exception as e:
            logger.error(f"清空数据失败: {e}")
            return False

    # ========== 备份和恢复 ==========
    def backup(self, backup_dir: str = None) -> str:
        """
        备份 ChromaDB 数据

        Args:
            backup_dir: 备份目录，默认为 ./chroma_backups/

        Returns:
            备份文件路径
        """
        try:
            if backup_dir is None:
                backup_dir = "./chroma_backups"

            backup_path = Path(backup_dir)
            backup_path.mkdir(parents=True, exist_ok=True)

            # 生成备份文件名（带时间戳）
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            backup_file = backup_path / f"chroma_backup_{timestamp}.zip"

            # 压缩 ChromaDB 目录
            shutil.make_archive(
                str(backup_file.with_suffix('')),  # 去掉 .zip 后缀
                'zip',
                self.chroma_dir.parent,
                self.chroma_dir.name
            )

            logger.info(f"ChromaDB 已备份到: {backup_file}")
            return str(backup_file)
        except Exception as e:
            logger.error(f"备份失败: {e}")
            return ""

    def restore(self, backup_file: str) -> bool:
        """
        恢复 ChromaDB 数据

        Args:
            backup_file: 备份文件路径

        Returns:
            是否恢复成功
        """
        try:
            backup_path = Path(backup_file)
            if not backup_path.exists():
                logger.error(f"备份文件不存在: {backup_file}")
                return False

            # 删除现有数据
            if self.chroma_dir.exists():
                shutil.rmtree(self.chroma_dir)

            # 解压备份
            shutil.unpack_archive(
                str(backup_path),
                self.chroma_dir.parent
            )

            logger.info(f"ChromaDB 已从备份恢复: {backup_file}")
            return True
        except Exception as e:
            logger.error(f"恢复失败: {e}")
            return False

    # ========== 导出和导入 ==========
    def export_to_json(self, output_file: str = None) -> str:
        """
        导出所有数据为 JSON 文件

        Args:
            output_file: 输出文件路径，默认为 ./chroma_export.json

        Returns:
            导出文件路径
        """
        try:
            if output_file is None:
                output_file = "./chroma_export.json"

            chunks = self.get_all_chunks()
            stats = self.get_statistics()

            export_data = {
                "export_time": datetime.now().isoformat(),
                "statistics": stats,
                "chunks": chunks,
            }

            with open(output_file, 'w', encoding='utf-8') as f:
                json.dump(export_data, f, ensure_ascii=False, indent=2)

            logger.info(f"数据已导出到: {output_file}")
            return output_file
        except Exception as e:
            logger.error(f"导出失败: {e}")
            return ""

    def get_chroma_dir_size(self) -> str:
        """获取 ChromaDB 目录大小"""
        try:
            total_size = 0
            for path in self.chroma_dir.rglob('*'):
                if path.is_file():
                    total_size += path.stat().st_size

            # 转换为可读格式
            for unit in ['B', 'KB', 'MB', 'GB']:
                if total_size < 1024:
                    return f"{total_size:.2f} {unit}"
                total_size /= 1024

            return f"{total_size:.2f} TB"
        except Exception as e:
            logger.error(f"获取目录大小失败: {e}")
            return "未知"

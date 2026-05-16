"""
文件处理工具模块
支持 PDF / TXT / Excel(CSV) 的文本提取
提取结果交给 RAG 服务切分并入库
"""
import os
import uuid
import logging
import aiofiles
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


async def save_upload_file(file_content: bytes, filename: str, upload_dir: str) -> str:
    """
    将上传的文件字节流保存到临时目录

    Args:
        file_content: 文件原始字节
        filename:     原始文件名（用于保留扩展名）
        upload_dir:   保存目录

    Returns:
        保存后文件的绝对路径
    """
    Path(upload_dir).mkdir(parents=True, exist_ok=True)

    ext = Path(filename).suffix.lower()
    unique_name = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(upload_dir, unique_name)

    async with aiofiles.open(file_path, "wb") as f:
        await f.write(file_content)

    logger.info(f"文件已保存: {file_path}")
    return file_path


def extract_text_from_pdf(file_path: str) -> str:
    """
    从 PDF 文件提取纯文本
    使用 pypdf 库（纯 Python，无需 poppler）
    """
    try:
        import pypdf

        parts = []
        with open(file_path, "rb") as f:
            reader = pypdf.PdfReader(f)
            for idx, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                if text.strip():
                    parts.append(f"[第{idx + 1}页]\n{text}")

        if not parts:
            raise ValueError("PDF 中未提取到任何文字（可能是扫描件，需要 OCR）")

        return "\n\n".join(parts)

    except ImportError:
        raise RuntimeError("请安装 pypdf: pip install pypdf")
    except Exception as e:
        logger.error(f"PDF 提取失败: {e}")
        raise ValueError(f"PDF 读取失败: {e}")


def extract_text_from_txt(file_path: str) -> str:
    """
    从 TXT / Markdown 文件提取文本
    自动尝试多种编码（UTF-8 → GBK → latin-1）
    """
    for enc in ("utf-8", "gbk", "utf-16", "latin-1"):
        try:
            with open(file_path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue

    raise ValueError("文件编码无法识别，请另存为 UTF-8 格式后重新上传")


def extract_text_from_excel(file_path: str, ext: str) -> str:
    """
    从 Excel / CSV 提取文本
    每行转换为 "字段名: 值 | 字段名: 值" 格式，便于 RAG 语义检索

    适合格式:
      - 商品信息表（商品名、规格、价格、库存、发货时效）
      - FAQ 表（问题列 + 答案列）
      - 活动规则表
    """
    try:
        import pandas as pd

        if ext == ".csv":
            # CSV 同样尝试多种编码
            for enc in ("utf-8", "gbk"):
                try:
                    df = pd.read_csv(file_path, encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise ValueError("CSV 编码无法识别")
            sheets = {"Sheet1": df}
        else:
            xl = pd.ExcelFile(file_path)
            sheets = {name: pd.read_excel(file_path, sheet_name=name) for name in xl.sheet_names}

        all_lines = []
        for sheet_name, df in sheets.items():
            df = df.dropna(how="all")  # 删除全空行
            all_lines.append(f"【{sheet_name}】")

            for _, row in df.iterrows():
                row_parts = []
                for col, val in row.items():
                    if pd.notna(val) and str(val).strip():
                        row_parts.append(f"{col}: {str(val).strip()}")
                if row_parts:
                    all_lines.append(" | ".join(row_parts))

        return "\n".join(all_lines)

    except ImportError:
        raise RuntimeError("请安装 pandas 和 openpyxl: pip install pandas openpyxl")
    except Exception as e:
        logger.error(f"Excel/CSV 提取失败: {e}")
        raise ValueError(f"Excel/CSV 读取失败: {e}")


def extract_text(file_path: str, filename: str) -> str:
    """
    根据文件扩展名自动选择提取方式

    Args:
        file_path: 临时文件路径
        filename:  原始文件名（判断类型用）

    Returns:
        提取出的纯文本字符串
    """
    ext = Path(filename).suffix.lower()

    if ext == ".pdf":
        return extract_text_from_pdf(file_path)
    elif ext in (".txt", ".md"):
        return extract_text_from_txt(file_path)
    elif ext in (".xlsx", ".xls", ".csv"):
        return extract_text_from_excel(file_path, ext)
    else:
        raise ValueError(f"不支持的文件格式: {ext}，支持 PDF / TXT / MD / XLSX / XLS / CSV")


def get_file_type(filename: str) -> str:
    """将文件扩展名映射为统一的类型标识"""
    ext = Path(filename).suffix.lower()
    return {
        ".pdf": "pdf",
        ".txt": "txt",
        ".md": "txt",
        ".xlsx": "excel",
        ".xls": "excel",
        ".csv": "excel",
    }.get(ext, "unknown")

"""
HuggingFace 模型加载诊断脚本
用于检查模型缓存和网络连接
"""
import os
import sys
from pathlib import Path

# 设置 UTF-8 编码
if sys.platform == 'win32':
    os.environ['PYTHONIOENCODING'] = 'utf-8'

def check_model_cache():
    """检查模型缓存"""
    cache_dir = "./models_cache"
    model_name = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

    print("=" * 60)
    print("[诊断] HuggingFace 模型加载检查")
    print("=" * 60)

    # 检查缓存目录
    cache_path = Path(cache_dir)
    print(f"\n[缓存目录] {cache_path.absolute()}")
    print(f"   存在: {'YES' if cache_path.exists() else 'NO'}")

    if cache_path.exists():
        model_folder = cache_path / "models--sentence-transformers--paraphrase-multilingual-MiniLM-L12-v2"
        print(f"\n[模型文件夹] {model_folder.name}")
        print(f"   存在: {'YES' if model_folder.exists() else 'NO'}")

        if model_folder.exists():
            snapshots = model_folder / "snapshots"
            print(f"\n[快照目录] {snapshots.name}")
            print(f"   存在: {'YES' if snapshots.exists() else 'NO'}")

            if snapshots.exists():
                snapshot_dirs = list(snapshots.iterdir())
                print(f"   快照数: {len(snapshot_dirs)}")

                if snapshot_dirs:
                    latest = snapshot_dirs[0]
                    files = list(latest.iterdir())
                    print(f"   最新快照文件数: {len(files)}")
                    print(f"   [OK] 模型已缓存，可离线使用")

    # 检查环境变量
    print(f"\n[环境变量]")
    hf_endpoint = os.environ.get("HF_ENDPOINT", "未设置")
    print(f"   HF_ENDPOINT: {hf_endpoint}")

    hf_offline = os.environ.get("HF_HUB_OFFLINE", "未设置")
    print(f"   HF_HUB_OFFLINE: {hf_offline}")

    # 检查 .env 配置
    print(f"\n[.env 配置]")
    try:
        from config import settings
        print(f"   EMBEDDING_MODEL: {settings.EMBEDDING_MODEL}")
        print(f"   EMBEDDING_CACHE_DIR: {settings.EMBEDDING_CACHE_DIR}")
        print(f"   HF_ENDPOINT: {settings.HF_ENDPOINT or '(官方源)'}")
    except Exception as e:
        print(f"   [ERROR] 读取配置失败: {e}")

    print("\n" + "=" * 60)
    print("[建议]")
    print("=" * 60)
    print("""
1. 如果模型已缓存 [OK]，可以离线使用
2. 如果网络有问题，设置 HF_ENDPOINT 为空（使用官方源）
3. 如果官方源也无法访问，设置 HF_HUB_OFFLINE=1 强制离线模式
4. 重启后端服务使配置生效
    """)

if __name__ == "__main__":
    check_model_cache()


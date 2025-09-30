"""文件处理工具"""
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Tuple
from fastapi import UploadFile, HTTPException, status
from backend.core.config import settings
from backend.core.logger import logger

# 允许的文件扩展名
ALLOWED_EXTENSIONS = {".sql"}

# 最大文件大小 (50MB)
MAX_FILE_SIZE = 50 * 1024 * 1024


def validate_sql_file(file: UploadFile) -> None:
    """验证上传的 SQL 文件

    Args:
        file: 上传的文件

    Raises:
        HTTPException: 文件验证失败时抛出错误
    """
    # 检查文件扩展名
    file_ext = Path(file.filename).suffix.lower()
    if file_ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"不支持的文件类型，仅支持 {', '.join(ALLOWED_EXTENSIONS)}"
        )


async def save_uploaded_file(file: UploadFile, project_id: int) -> Tuple[str, str]:
    """保存上传的文件

    Args:
        file: 上传的文件
        project_id: 项目 ID

    Returns:
        (文件路径, 原始文件名)

    Raises:
        HTTPException: 文件保存失败时抛出错误
    """
    # 验证文件
    validate_sql_file(file)

    # 创建存储目录
    storage_dir = Path(settings.STORAGE_SQL_PATH)
    storage_dir.mkdir(parents=True, exist_ok=True)

    # 生成唯一文件名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = str(uuid.uuid4())[:8]
    file_ext = Path(file.filename).suffix
    new_filename = f"project_{project_id}_{timestamp}_{unique_id}{file_ext}"

    file_path = storage_dir / new_filename

    # 保存文件并检查大小
    try:
        total_size = 0
        with open(file_path, "wb") as f:
            while chunk := await file.read(8192):  # 8KB 块
                total_size += len(chunk)
                if total_size > MAX_FILE_SIZE:
                    # 删除已写入的文件
                    f.close()
                    os.remove(file_path)
                    raise HTTPException(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        detail=f"文件大小超过限制 ({MAX_FILE_SIZE // (1024 * 1024)}MB)"
                    )
                f.write(chunk)

        logger.info(f"文件保存成功: {file_path} (大小: {total_size} bytes)")
        return str(file_path), file.filename

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文件保存失败: {e}")
        # 清理可能创建的文件
        if file_path.exists():
            os.remove(file_path)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="文件保存失败"
        )


def delete_file(file_path: str) -> None:
    """删除文件

    Args:
        file_path: 文件路径
    """
    try:
        path = Path(file_path)
        if path.exists():
            os.remove(path)
            logger.info(f"文件已删除: {file_path}")
    except Exception as e:
        logger.error(f"删除文件失败: {file_path}, 错误: {e}")
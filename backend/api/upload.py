"""文件上传 API"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.models.user import User
from backend.models.project import Project
from backend.models.analysis import Analysis, AnalysisStatus
from backend.api.dependencies import get_current_user
from backend.utils.file_handler import save_uploaded_file
from backend.core.logger import logger

router = APIRouter(prefix="/projects", tags=["文件上传"])


@router.post("/{project_id}/upload")
async def upload_sql_file(
    project_id: int,
    file: UploadFile = File(..., description="SQL 文件"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """上传 SQL 文件到项目

    Args:
        project_id: 项目 ID
        file: SQL 文件
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        上传结果和分析记录 ID

    Raises:
        HTTPException: 项目不存在或无权访问时抛出 404 错误
    """
    # 验证项目存在且属于当前用户
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="项目不存在或无权访问"
        )

    # 保存文件
    file_path, original_filename = await save_uploaded_file(file, project_id)

    # 创建分析记录
    analysis = Analysis(
        project_id=project_id,
        original_sql_filename=original_filename,
        original_sql_path=file_path,
        parsed_json_path="",  # 将在分析时填充
        generated_html_path="",  # 将在生成报告时填充
        status=AnalysisStatus.pending
    )

    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    logger.info(
        f"用户 {current_user.username} 上传文件到项目 {project.project_name}: "
        f"{original_filename} (分析ID: {analysis.id})"
    )

    return {
        "message": "文件上传成功",
        "analysis_id": analysis.id,
        "filename": original_filename,
        "status": analysis.status
    }
"""分析记录 API"""
from typing import List
from datetime import datetime
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.models.user import User
from backend.models.project import Project
from backend.models.analysis import Analysis, AnalysisStatus
from backend.api.schemas import AnalysisResponse
from backend.api.dependencies import get_current_user
from backend.services.analysis_service import AnalysisService
from backend.generator.html_generator import HTMLGenerator
from backend.core.logger import logger

router = APIRouter(prefix="/projects", tags=["分析记录"])


@router.get("/{project_id}/analyses", response_model=List[AnalysisResponse])
async def get_project_analyses(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取项目的所有分析记录

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        分析记录列表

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

    # 获取分析记录
    analyses = db.query(Analysis).filter(
        Analysis.project_id == project_id
    ).order_by(Analysis.created_at.desc()).all()

    return [AnalysisResponse.model_validate(a) for a in analyses]


@router.get("/{project_id}/analyses/{analysis_id}", response_model=AnalysisResponse)
async def get_analysis_detail(
    project_id: int,
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取分析记录详情

    Args:
        project_id: 项目 ID
        analysis_id: 分析记录 ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        分析记录详情

    Raises:
        HTTPException: 记录不存在或无权访问时抛出 404 错误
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

    # 获取分析记录
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.project_id == project_id
    ).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析记录不存在"
        )

    return AnalysisResponse.model_validate(analysis)


@router.post("/{project_id}/analyses/{analysis_id}/analyze")
async def trigger_analysis(
    project_id: int,
    analysis_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """触发 SQL 分析任务

    Args:
        project_id: 项目 ID
        analysis_id: 分析记录 ID
        background_tasks: 后台任务
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        分析任务信息

    Raises:
        HTTPException: 项目或分析记录不存在时抛出 404 错误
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

    # 获取分析记录
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.project_id == project_id
    ).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析记录不存在"
        )

    # 检查 SQL 文件是否存在
    sql_file_path = Path(analysis.original_sql_path)
    if not sql_file_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SQL 文件不存在"
        )

    # 更新状态为分析中
    analysis.status = AnalysisStatus.analyzing
    db.commit()

    # 添加后台任务
    background_tasks.add_task(
        run_analysis_task,
        analysis_id=analysis_id,
        sql_file_path=str(sql_file_path),
        original_filename=analysis.original_sql_filename,
        project_id=project_id
    )

    logger.info(f"分析任务已触发: 分析ID={analysis_id}, 项目ID={project_id}")

    return {
        "message": "分析任务已启动",
        "analysis_id": analysis_id,
        "status": analysis.status
    }


def run_analysis_task(
    analysis_id: int,
    sql_file_path: str,
    original_filename: str,
    project_id: int
):
    """运行分析任务(后台任务)

    Args:
        analysis_id: 分析记录 ID
        sql_file_path: SQL 文件路径
        original_filename: 原始文件名
        project_id: 项目 ID
    """
    from backend.core.database import SessionLocal

    db = SessionLocal()

    try:
        # 构建输出 JSON 路径
        json_filename = f"project_{project_id}_analysis_{analysis_id}.json"
        json_path = Path("storage/json") / json_filename

        # 确保 JSON 目录存在
        json_path.parent.mkdir(parents=True, exist_ok=True)

        # 执行分析
        analysis_service = AnalysisService()
        result = analysis_service.analyze_sql_file(
            sql_file_path=sql_file_path,
            original_filename=original_filename,
            output_json_path=str(json_path)
        )

        # 更新数据库记录
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        if analysis:
            analysis.status = AnalysisStatus.completed
            analysis.parsed_json_path = str(json_path)
            analysis.table_count = result.statistics.table_count
            analysis.field_count = result.statistics.field_count
            analysis.relationship_count = result.statistics.relationship_count
            analysis.completed_at = datetime.now()
            analysis.error_message = None

            db.commit()

            logger.info(f"分析任务完成: 分析ID={analysis_id}")

    except Exception as e:
        logger.error(f"分析任务失败: 分析ID={analysis_id}, 错误: {str(e)}")

        # 更新状态为失败
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        if analysis:
            analysis.status = AnalysisStatus.failed
            analysis.error_message = str(e)
            analysis.completed_at = datetime.now()
            db.commit()

    finally:
        db.close()


@router.get("/{project_id}/analyses/{analysis_id}/result")
async def get_analysis_result(
    project_id: int,
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取分析结果 JSON

    Args:
        project_id: 项目 ID
        analysis_id: 分析记录 ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        JSON 分析结果

    Raises:
        HTTPException: 项目或分析记录不存在时抛出 404 错误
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

    # 获取分析记录
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.project_id == project_id
    ).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析记录不存在"
        )

    # 检查分析是否完成
    if analysis.status != AnalysisStatus.completed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"分析尚未完成,当前状态: {analysis.status}"
        )

    # 读取 JSON 文件
    json_path = Path(analysis.parsed_json_path)
    if not json_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析结果文件不存在"
        )

    try:
        import json
        with open(json_path, 'r', encoding='utf-8') as f:
            result = json.load(f)
        return result
    except Exception as e:
        logger.error(f"读取分析结果失败: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="读取分析结果失败"
        )


@router.post("/{project_id}/analyses/{analysis_id}/generate-report")
async def generate_html_report(
    project_id: int,
    analysis_id: int,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """生成 HTML 报告

    Args:
        project_id: 项目 ID
        analysis_id: 分析记录 ID
        background_tasks: 后台任务
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        报告生成任务信息

    Raises:
        HTTPException: 项目或分析记录不存在时抛出 404 错误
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

    # 获取分析记录
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.project_id == project_id
    ).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析记录不存在"
        )

    # 检查分析是否完成
    if analysis.status != AnalysisStatus.completed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"分析尚未完成,当前状态: {analysis.status}"
        )

    # 检查 JSON 文件是否存在
    json_path = Path(analysis.parsed_json_path)
    if not json_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析结果文件不存在"
        )

    # 添加后台任务
    background_tasks.add_task(
        run_html_generation_task,
        analysis_id=analysis_id,
        json_file_path=str(json_path),
        project_id=project_id
    )

    logger.info(f"HTML 报告生成任务已触发: 分析ID={analysis_id}, 项目ID={project_id}")

    return {
        "message": "HTML 报告生成任务已启动",
        "analysis_id": analysis_id
    }


def run_html_generation_task(
    analysis_id: int,
    json_file_path: str,
    project_id: int
):
    """运行 HTML 报告生成任务(后台任务)

    Args:
        analysis_id: 分析记录 ID
        json_file_path: JSON 文件路径
        project_id: 项目 ID
    """
    from backend.core.database import SessionLocal

    db = SessionLocal()

    try:
        # 构建输出 HTML 路径
        html_filename = f"project_{project_id}_analysis_{analysis_id}.html"
        html_path = Path("storage/html") / html_filename

        # 确保 HTML 目录存在
        html_path.parent.mkdir(parents=True, exist_ok=True)

        # 生成 HTML 报告
        generator = HTMLGenerator()
        result_path = generator.generate_from_json(
            json_file_path=json_file_path,
            output_file_path=str(html_path)
        )

        # 更新数据库记录
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        if analysis:
            analysis.generated_html_path = result_path
            db.commit()

            logger.info(f"HTML 报告生成完成: 分析ID={analysis_id}, 路径={result_path}")

    except Exception as e:
        logger.error(f"HTML 报告生成失败: 分析ID={analysis_id}, 错误: {str(e)}")

    finally:
        db.close()


@router.get("/{project_id}/analyses/{analysis_id}/download/sql")
async def download_sql_file(
    project_id: int,
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """下载原始 SQL 文件

    Args:
        project_id: 项目 ID
        analysis_id: 分析记录 ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        SQL 文件

    Raises:
        HTTPException: 项目或分析记录不存在时抛出 404 错误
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

    # 获取分析记录
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.project_id == project_id
    ).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析记录不存在"
        )

    # 检查 SQL 文件是否存在
    sql_path = Path(analysis.original_sql_path)
    if not sql_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="SQL 文件不存在"
        )

    return FileResponse(
        path=str(sql_path),
        filename=analysis.original_sql_filename,
        media_type='application/sql'
    )


@router.get("/{project_id}/analyses/{analysis_id}/download/json")
async def download_json_file(
    project_id: int,
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """下载 JSON 分析结果

    Args:
        project_id: 项目 ID
        analysis_id: 分析记录 ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        JSON 文件

    Raises:
        HTTPException: 项目或分析记录不存在时抛出 404 错误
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

    # 获取分析记录
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.project_id == project_id
    ).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析记录不存在"
        )

    # 检查分析是否完成
    if analysis.status != AnalysisStatus.completed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"分析尚未完成,当前状态: {analysis.status}"
        )

    # 检查 JSON 文件是否存在
    json_path = Path(analysis.parsed_json_path)
    if not json_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析结果文件不存在"
        )

    filename = f"analysis_{analysis_id}.json"
    return FileResponse(
        path=str(json_path),
        filename=filename,
        media_type='application/json'
    )


@router.get("/{project_id}/analyses/{analysis_id}/download/html")
async def download_html_file(
    project_id: int,
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """下载 HTML 报告

    Args:
        project_id: 项目 ID
        analysis_id: 分析记录 ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        HTML 文件

    Raises:
        HTTPException: 项目或分析记录不存在时抛出 404 错误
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

    # 获取分析记录
    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.project_id == project_id
    ).first()

    if not analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="分析记录不存在"
        )

    # 检查 HTML 文件是否存在
    if not analysis.generated_html_path:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="HTML 报告尚未生成"
        )

    html_path = Path(analysis.generated_html_path)
    if not html_path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="HTML 报告文件不存在"
        )

    filename = f"database_report_{analysis_id}.html"
    return FileResponse(
        path=str(html_path),
        filename=filename,
        media_type='text/html'
    )
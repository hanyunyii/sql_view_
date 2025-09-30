"""项目管理 API"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.models.user import User
from backend.models.project import Project
from backend.api.schemas import ProjectCreate, ProjectUpdate, ProjectResponse
from backend.api.dependencies import get_current_user
from backend.core.logger import logger

router = APIRouter(prefix="/projects", tags=["项目管理"])


@router.post("", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """创建项目

    Args:
        project_data: 项目数据
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        创建的项目信息
    """
    new_project = Project(
        user_id=current_user.id,
        project_name=project_data.project_name,
        description=project_data.description
    )

    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    logger.info(f"用户 {current_user.username} 创建项目: {new_project.project_name} (ID: {new_project.id})")

    return ProjectResponse.model_validate(new_project)


@router.get("", response_model=List[ProjectResponse])
async def get_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取当前用户的所有项目

    Args:
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        项目列表
    """
    projects = db.query(Project).filter(Project.user_id == current_user.id).order_by(
        Project.created_at.desc()
    ).all()

    return [ProjectResponse.model_validate(p) for p in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """获取项目详情

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        项目详情

    Raises:
        HTTPException: 项目不存在或无权访问时抛出 404 错误
    """
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="项目不存在或无权访问"
        )

    return ProjectResponse.model_validate(project)


@router.put("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: int,
    project_data: ProjectUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """更新项目

    Args:
        project_id: 项目 ID
        project_data: 更新数据
        current_user: 当前登录用户
        db: 数据库会话

    Returns:
        更新后的项目信息

    Raises:
        HTTPException: 项目不存在或无权访问时抛出 404 错误
    """
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="项目不存在或无权访问"
        )

    # 更新字段
    if project_data.project_name is not None:
        project.project_name = project_data.project_name
    if project_data.description is not None:
        project.description = project_data.description

    db.commit()
    db.refresh(project)

    logger.info(f"用户 {current_user.username} 更新项目: {project.project_name} (ID: {project.id})")

    return ProjectResponse.model_validate(project)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """删除项目

    Args:
        project_id: 项目 ID
        current_user: 当前登录用户
        db: 数据库会话

    Raises:
        HTTPException: 项目不存在或无权访问时抛出 404 错误
    """
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == current_user.id
    ).first()

    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="项目不存在或无权访问"
        )

    logger.info(f"用户 {current_user.username} 删除项目: {project.project_name} (ID: {project.id})")

    db.delete(project)
    db.commit()

    return None
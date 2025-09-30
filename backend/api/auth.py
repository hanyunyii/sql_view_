"""用户认证 API"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from backend.core.database import get_db
from backend.models.user import User
from backend.api.schemas import (
    UserRegister,
    UserLogin,
    UserResponse,
    TokenResponse
)
from backend.api.dependencies import get_current_user
from backend.utils.security import hash_password, verify_password, create_access_token
from backend.core.logger import logger

router = APIRouter(prefix="/auth", tags=["认证"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(user_data: UserRegister, db: Session = Depends(get_db)):
    """用户注册

    Args:
        user_data: 用户注册数据
        db: 数据库会话

    Returns:
        Token 和用户信息

    Raises:
        HTTPException: 用户名已存在时抛出 400 错误
    """
    # 检查用户名是否已存在
    existing_user = db.query(User).filter(User.username == user_data.username).first()
    if existing_user:
        logger.warning(f"注册失败: 用户名 {user_data.username} 已存在")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="用户名已存在"
        )

    # 检查邮箱是否已存在
    if user_data.email:
        existing_email = db.query(User).filter(User.email == user_data.email).first()
        if existing_email:
            logger.warning(f"注册失败: 邮箱 {user_data.email} 已存在")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="邮箱已被注册"
            )

    # 创建新用户
    new_user = User(
        username=user_data.username,
        password_hash=hash_password(user_data.password),
        email=user_data.email
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    logger.info(f"用户注册成功: {new_user.username} (ID: {new_user.id})")

    # 生成访问令牌
    access_token = create_access_token(data={"sub": str(new_user.id)})

    return TokenResponse(
        access_token=access_token,
        user=UserResponse.model_validate(new_user)
    )


@router.post("/login", response_model=TokenResponse)
async def login(user_data: UserLogin, db: Session = Depends(get_db)):
    """用户登录

    Args:
        user_data: 用户登录数据
        db: 数据库会话

    Returns:
        Token 和用户信息

    Raises:
        HTTPException: 用户名或密码错误时抛出 401 错误
    """
    # 查询用户
    user = db.query(User).filter(User.username == user_data.username).first()

    # 验证用户和密码
    if not user or not verify_password(user_data.password, user.password_hash):
        logger.warning(f"登录失败: 用户名 {user_data.username} 密码错误")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="用户名或密码错误",
            headers={"WWW-Authenticate": "Bearer"},
        )

    logger.info(f"用户登录成功: {user.username} (ID: {user.id})")

    # 生成访问令牌
    access_token = create_access_token(data={"sub": str(user.id)})

    return TokenResponse(
        access_token=access_token,
        user=UserResponse.model_validate(user)
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(current_user: User = Depends(get_current_user)):
    """获取当前登录用户信息

    Args:
        current_user: 当前登录用户

    Returns:
        用户信息
    """
    return UserResponse.model_validate(current_user)
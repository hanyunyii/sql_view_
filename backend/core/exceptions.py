"""自定义异常和错误处理

统一的错误响应格式和异常处理
"""
from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
from typing import Any, Optional
from backend.core.logger import logger


class APIException(HTTPException):
    """API 异常基类"""

    def __init__(
        self,
        status_code: int,
        message: str,
        code: str = "ERROR",
        details: Optional[Any] = None
    ):
        super().__init__(status_code=status_code, detail=message)
        self.code = code
        self.details = details


class BadRequestException(APIException):
    """400 错误请求"""
    def __init__(self, message: str = "错误的请求", details: Optional[Any] = None):
        super().__init__(
            status_code=400,
            message=message,
            code="BAD_REQUEST",
            details=details
        )


class UnauthorizedException(APIException):
    """401 未授权"""
    def __init__(self, message: str = "未授权访问", details: Optional[Any] = None):
        super().__init__(
            status_code=401,
            message=message,
            code="UNAUTHORIZED",
            details=details
        )


class ForbiddenException(APIException):
    """403 禁止访问"""
    def __init__(self, message: str = "禁止访问", details: Optional[Any] = None):
        super().__init__(
            status_code=403,
            message=message,
            code="FORBIDDEN",
            details=details
        )


class NotFoundException(APIException):
    """404 未找到"""
    def __init__(self, message: str = "资源未找到", details: Optional[Any] = None):
        super().__init__(
            status_code=404,
            message=message,
            code="NOT_FOUND",
            details=details
        )


class ConflictException(APIException):
    """409 冲突"""
    def __init__(self, message: str = "资源冲突", details: Optional[Any] = None):
        super().__init__(
            status_code=409,
            message=message,
            code="CONFLICT",
            details=details
        )


class ValidationException(APIException):
    """422 验证失败"""
    def __init__(self, message: str = "数据验证失败", details: Optional[Any] = None):
        super().__init__(
            status_code=422,
            message=message,
            code="VALIDATION_ERROR",
            details=details
        )


class InternalServerException(APIException):
    """500 服务器内部错误"""
    def __init__(self, message: str = "服务器内部错误", details: Optional[Any] = None):
        super().__init__(
            status_code=500,
            message=message,
            code="INTERNAL_SERVER_ERROR",
            details=details
        )


async def api_exception_handler(request: Request, exc: APIException) -> JSONResponse:
    """API 异常处理器"""
    logger.error(f"API异常: {exc.code} - {exc.detail}")

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "code": exc.code,
            "message": exc.detail,
            "details": exc.details,
            "path": str(request.url.path)
        }
    )


async def general_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """通用异常处理器"""
    logger.exception(f"未捕获的异常: {str(exc)}")

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "code": "INTERNAL_SERVER_ERROR",
            "message": "服务器内部错误",
            "details": str(exc) if logger.level <= 10 else None,  # DEBUG模式显示详情
            "path": str(request.url.path)
        }
    )
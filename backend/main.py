"""FastAPI 应用入口"""
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.core.config import settings
from backend.api import auth, projects, upload, analyses
from backend.core.logger import logger
from backend.core.exceptions import (
    APIException,
    api_exception_handler,
    general_exception_handler
)

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="SQL 数据库可视化分析工具",
    version=settings.VERSION
)

# 注册异常处理器
app.add_exception_handler(APIException, api_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# 配置 CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 注册路由
app.include_router(auth.router, prefix="/api")
app.include_router(projects.router, prefix="/api")
app.include_router(upload.router, prefix="/api")
app.include_router(analyses.router, prefix="/api")

# 配置静态文件服务
storage_path = Path("storage")
html_path = storage_path / "html"
html_path.mkdir(parents=True, exist_ok=True)

# 挂载静态文件目录
app.mount("/storage/html", StaticFiles(directory=str(html_path)), name="html")

logger.info("FastAPI 应用已启动")
logger.info(f"静态文件目录: {html_path}")


@app.get("/")
async def root():
    """健康检查接口"""
    return {
        "message": "SQL View API",
        "version": settings.VERSION,
        "status": "running"
    }


@app.get("/health")
async def health_check():
    """健康检查"""
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
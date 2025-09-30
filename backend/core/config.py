"""配置文件"""
from typing import List
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """应用配置"""
    # 项目信息
    PROJECT_NAME: str = "SQL View API"
    VERSION: str = "0.1.0"

    # CORS 配置
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://localhost:3002",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:3001",
        "http://127.0.0.1:3002",
    ]

    # 数据库配置
    MYSQL_HOST: str = "8.138.227.16"
    MYSQL_PORT: int = 3306
    MYSQL_USER: str = "root"
    MYSQL_PASSWORD: str = "jqh777"
    MYSQL_DATABASE: str = "sql_view"

    # JWT 配置
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 天

    # 文件存储路径
    STORAGE_SQL_PATH: str = "storage/sql"
    STORAGE_JSON_PATH: str = "storage/json"
    STORAGE_HTML_PATH: str = "storage/html"

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
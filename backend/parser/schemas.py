"""分析结果数据结构定义

定义 SQL 分析结果的 JSON 数据结构
"""
from typing import List, Optional, Dict
from pydantic import BaseModel, Field


class FieldSchema(BaseModel):
    """字段信息"""
    name: str = Field(..., description="字段名")
    type: str = Field(..., description="字段类型")
    length: Optional[int] = Field(None, description="字段长度")
    nullable: bool = Field(True, description="是否允许为空")
    default: Optional[str] = Field(None, description="默认值")
    comment: Optional[str] = Field(None, description="字段注释")
    is_primary_key: bool = Field(False, description="是否为主键")
    is_foreign_key: bool = Field(False, description="是否为外键")
    foreign_table: Optional[str] = Field(None, description="外键关联表")
    foreign_field: Optional[str] = Field(None, description="外键关联字段")
    chinese_name: Optional[str] = Field(None, description="中文名称")


class IndexSchema(BaseModel):
    """索引信息"""
    name: str = Field(..., description="索引名称")
    fields: List[str] = Field(..., description="索引字段列表")
    is_unique: bool = Field(False, description="是否唯一索引")


class TableSchema(BaseModel):
    """表信息"""
    name: str = Field(..., description="表名")
    comment: Optional[str] = Field(None, description="表注释")
    fields: List[FieldSchema] = Field(..., description="字段列表")
    primary_keys: List[str] = Field(..., description="主键字段列表")
    indexes: List[IndexSchema] = Field(default_factory=list, description="索引列表")
    engine: Optional[str] = Field(None, description="存储引擎")
    charset: Optional[str] = Field(None, description="字符集")
    field_count: int = Field(..., description="字段数量")


class RelationshipSchema(BaseModel):
    """表关系信息"""
    from_table: str = Field(..., description="源表")
    from_field: str = Field(..., description="源字段")
    to_table: str = Field(..., description="目标表")
    to_field: str = Field(..., description="目标字段")
    strength: str = Field(..., description="关系强度: strong/medium/weak")
    confidence: int = Field(..., description="置信度 0-100")


class DatabaseStatistics(BaseModel):
    """数据库统计信息"""
    table_count: int = Field(..., description="表数量")
    field_count: int = Field(..., description="字段总数")
    relationship_count: int = Field(..., description="关系数量")
    strong_relationship_count: int = Field(..., description="强关系数量")
    medium_relationship_count: int = Field(..., description="中等关系数量")
    weak_relationship_count: int = Field(..., description="弱关系数量")


class AnalysisResult(BaseModel):
    """完整的分析结果"""
    database_name: str = Field(..., description="数据库名称")
    original_filename: str = Field(..., description="原始 SQL 文件名")
    statistics: DatabaseStatistics = Field(..., description="统计信息")
    tables: List[TableSchema] = Field(..., description="表列表")
    relationships: List[RelationshipSchema] = Field(..., description="关系列表")
    field_mappings: Dict[str, Dict[str, str]] = Field(..., description="字段映射 {table: {field: chinese_name}}")
    analysis_time: str = Field(..., description="分析时间")

    class Config:
        json_schema_extra = {
            "example": {
                "database_name": "example_db",
                "original_filename": "example.sql",
                "statistics": {
                    "table_count": 5,
                    "field_count": 50,
                    "relationship_count": 10,
                    "strong_relationship_count": 5,
                    "medium_relationship_count": 3,
                    "weak_relationship_count": 2
                },
                "tables": [
                    {
                        "name": "users",
                        "comment": "用户表",
                        "fields": [
                            {
                                "name": "id",
                                "type": "INT",
                                "length": None,
                                "nullable": False,
                                "default": None,
                                "comment": "用户ID",
                                "is_primary_key": True,
                                "is_foreign_key": False,
                                "foreign_table": None,
                                "foreign_field": None,
                                "chinese_name": "用户ID"
                            }
                        ],
                        "primary_keys": ["id"],
                        "indexes": [],
                        "engine": "InnoDB",
                        "charset": "utf8mb4",
                        "field_count": 1
                    }
                ],
                "relationships": [
                    {
                        "from_table": "orders",
                        "from_field": "user_id",
                        "to_table": "users",
                        "to_field": "id",
                        "strength": "medium",
                        "confidence": 80
                    }
                ],
                "field_mappings": {
                    "users": {
                        "id": "用户ID",
                        "username": "用户名"
                    }
                },
                "analysis_time": "2025-09-30 12:00:00"
            }
        }
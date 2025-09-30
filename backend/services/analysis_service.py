"""SQL 分析服务

整合 SQL 解析、关系分析和字段映射功能
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

from backend.parser.sql_parser import SQLParser
from backend.parser.relationship_analyzer import RelationshipAnalyzer
from backend.parser.field_mapper import FieldMapper
from backend.parser.schemas import (
    AnalysisResult,
    TableSchema,
    FieldSchema,
    RelationshipSchema,
    DatabaseStatistics,
    IndexSchema,
)
from backend.core.logger import logger


class AnalysisService:
    """SQL 分析服务"""

    def __init__(self):
        self.parser = SQLParser()

    def analyze_sql_file(
        self,
        sql_file_path: str,
        original_filename: str,
        output_json_path: str
    ) -> AnalysisResult:
        """分析 SQL 文件

        Args:
            sql_file_path: SQL 文件路径
            original_filename: 原始文件名
            output_json_path: 输出 JSON 文件路径

        Returns:
            分析结果对象

        Raises:
            Exception: 分析失败时抛出异常
        """
        try:
            logger.info(f"开始分析 SQL 文件: {sql_file_path}")

            # 1. 解析 SQL 文件
            tables = self.parser.parse_file(sql_file_path)
            if not tables:
                raise ValueError("未解析到任何表定义")

            # 2. 分析表关系
            relationship_analyzer = RelationshipAnalyzer(tables)
            relationships = relationship_analyzer.analyze()

            # 3. 生成字段映射
            field_mapper = FieldMapper(tables)
            field_mappings = field_mapper.generate_mappings()

            # 4. 构建分析结果
            analysis_result = self._build_analysis_result(
                tables=tables,
                relationships=relationships,
                field_mappings=field_mappings,
                original_filename=original_filename,
            )

            # 5. 保存 JSON 文件
            self._save_json_result(analysis_result, output_json_path)

            logger.info(
                f"SQL 分析完成: {len(tables)} 个表, "
                f"{sum(len(t.fields) for t in tables)} 个字段, "
                f"{len(relationships)} 个关系"
            )

            return analysis_result

        except Exception as e:
            logger.error(f"SQL 分析失败: {str(e)}")
            raise

    def _build_analysis_result(
        self,
        tables,
        relationships,
        field_mappings,
        original_filename: str,
    ) -> AnalysisResult:
        """构建分析结果对象"""

        # 构建表结构
        table_schemas = []
        total_field_count = 0

        for table in tables:
            field_schemas = []

            for field in table.fields:
                # 获取字段的中文名
                chinese_name = field_mappings.get(table.name, {}).get(field.name)

                field_schema = FieldSchema(
                    name=field.name,
                    type=field.type,
                    length=field.length,
                    nullable=field.nullable,
                    default=field.default,
                    comment=field.comment,
                    is_primary_key=field.is_primary_key,
                    is_foreign_key=field.is_foreign_key,
                    foreign_table=field.foreign_table,
                    foreign_field=field.foreign_field,
                    chinese_name=chinese_name,
                )
                field_schemas.append(field_schema)

            # 构建索引信息(简化处理)
            index_schemas = [
                IndexSchema(name=idx.get("name", ""), fields=idx.get("fields", []), is_unique=idx.get("unique", False))
                for idx in table.indexes
            ]

            table_schema = TableSchema(
                name=table.name,
                comment=table.comment,
                fields=field_schemas,
                primary_keys=table.primary_keys,
                indexes=index_schemas,
                engine=table.engine,
                charset=table.charset,
                field_count=len(field_schemas),
            )

            table_schemas.append(table_schema)
            total_field_count += len(field_schemas)

        # 构建关系结构
        relationship_schemas = [
            RelationshipSchema(
                from_table=rel.from_table,
                from_field=rel.from_field,
                to_table=rel.to_table,
                to_field=rel.to_field,
                strength=rel.strength,
                confidence=rel.confidence,
            )
            for rel in relationships
        ]

        # 统计关系强度
        strong_count = sum(1 for rel in relationships if rel.strength == "strong")
        medium_count = sum(1 for rel in relationships if rel.strength == "medium")
        weak_count = sum(1 for rel in relationships if rel.strength == "weak")

        # 构建统计信息
        statistics = DatabaseStatistics(
            table_count=len(tables),
            field_count=total_field_count,
            relationship_count=len(relationships),
            strong_relationship_count=strong_count,
            medium_relationship_count=medium_count,
            weak_relationship_count=weak_count,
        )

        # 构建完整结果
        analysis_result = AnalysisResult(
            database_name=Path(original_filename).stem,  # 使用文件名作为数据库名
            original_filename=original_filename,
            statistics=statistics,
            tables=table_schemas,
            relationships=relationship_schemas,
            field_mappings=field_mappings,
            analysis_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        )

        return analysis_result

    def _save_json_result(self, analysis_result: AnalysisResult, output_path: str):
        """保存分析结果为 JSON 文件

        Args:
            analysis_result: 分析结果对象
            output_path: 输出文件路径
        """
        try:
            # 确保输出目录存在
            output_dir = Path(output_path).parent
            output_dir.mkdir(parents=True, exist_ok=True)

            # 将 Pydantic 模型转换为 JSON
            json_data = analysis_result.model_dump(mode='json')

            # 写入文件
            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(json_data, f, ensure_ascii=False, indent=2)

            logger.info(f"分析结果已保存: {output_path}")

        except Exception as e:
            logger.error(f"保存 JSON 结果失败: {str(e)}")
            raise
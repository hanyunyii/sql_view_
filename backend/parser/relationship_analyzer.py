"""表关系分析模块

分析表之间的关系,包括显式外键和隐式关系推断
"""
import re
from typing import List, Dict, Tuple, Optional
from backend.parser.sql_parser import TableDefinition, TableField
from backend.core.logger import logger


class Relationship:
    """表关系定义"""

    # 关系强度等级
    STRENGTH_STRONG = "strong"      # 显式外键
    STRENGTH_MEDIUM = "medium"      # 字段名和类型匹配
    STRENGTH_WEAK = "weak"          # 仅字段名相似

    def __init__(self):
        self.from_table: str = ""
        self.from_field: str = ""
        self.to_table: str = ""
        self.to_field: str = ""
        self.strength: str = self.STRENGTH_WEAK
        self.confidence: int = 0  # 置信度 0-100

    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "from_table": self.from_table,
            "from_field": self.from_field,
            "to_table": self.to_table,
            "to_field": self.to_field,
            "strength": self.strength,
            "confidence": self.confidence,
        }


class RelationshipAnalyzer:
    """表关系分析器"""

    def __init__(self, tables: List[TableDefinition]):
        self.tables = tables
        self.relationships: List[Relationship] = []

        # 构建表名和字段索引
        self.table_index: Dict[str, TableDefinition] = {}
        self.field_index: Dict[str, List[Tuple[str, TableField]]] = {}

        self._build_indexes()

    def _build_indexes(self):
        """构建表和字段索引"""
        for table in self.tables:
            self.table_index[table.name.lower()] = table

            for field in table.fields:
                field_name = field.name.lower()
                if field_name not in self.field_index:
                    self.field_index[field_name] = []
                self.field_index[field_name].append((table.name, field))

    def analyze(self) -> List[Relationship]:
        """分析所有表关系

        Returns:
            关系列表
        """
        self.relationships = []

        # 1. 分析显式外键
        self._analyze_explicit_foreign_keys()

        # 2. 基于字段命名推断隐式关系
        self._analyze_implicit_relationships()

        logger.info(f"关系分析完成,共发现 {len(self.relationships)} 个关系")
        return self.relationships

    def _analyze_explicit_foreign_keys(self):
        """分析显式外键关系"""
        for table in self.tables:
            for field in table.fields:
                if field.is_foreign_key and field.foreign_table:
                    rel = Relationship()
                    rel.from_table = table.name
                    rel.from_field = field.name
                    rel.to_table = field.foreign_table
                    rel.to_field = field.foreign_field or "id"
                    rel.strength = Relationship.STRENGTH_STRONG
                    rel.confidence = 100

                    self.relationships.append(rel)
                    logger.debug(f"发现显式外键: {rel.from_table}.{rel.from_field} -> {rel.to_table}.{rel.to_field}")

    def _analyze_implicit_relationships(self):
        """基于字段命名推断隐式关系"""
        # 先分析所有相同字段名的关联
        self._analyze_common_fields()

        # 再分析外键命名模式
        for table in self.tables:
            for field in table.fields:
                # 跳过已经是外键的字段
                if field.is_foreign_key:
                    continue

                # 检查字段名是否符合外键命名模式
                potential_relations = self._find_potential_relations(table.name, field)

                for rel in potential_relations:
                    # 避免重复添加
                    if not self._is_duplicate_relationship(rel):
                        self.relationships.append(rel)
                        logger.debug(
                            f"推断隐式关系: {rel.from_table}.{rel.from_field} -> "
                            f"{rel.to_table}.{rel.to_field} (强度: {rel.strength}, 置信度: {rel.confidence})"
                        )

    def _analyze_common_fields(self):
        """分析相同字段名在多个表中出现的关联关系"""
        # 遍历所有字段索引
        for field_name, table_field_list in self.field_index.items():
            # 如果这个字段名在多个表中出现(至少2个)
            if len(table_field_list) >= 2:
                # 创建这些表之间的关联关系
                for i in range(len(table_field_list)):
                    for j in range(i + 1, len(table_field_list)):
                        table1_name, field1 = table_field_list[i]
                        table2_name, field2 = table_field_list[j]

                        # 创建双向关系
                        rel1 = Relationship()
                        rel1.from_table = table1_name
                        rel1.from_field = field1.name
                        rel1.to_table = table2_name
                        rel1.to_field = field2.name

                        # 根据字段类型匹配程度设置强度
                        if field1.type == field2.type:
                            rel1.strength = Relationship.STRENGTH_MEDIUM
                            rel1.confidence = 70
                        else:
                            rel1.strength = Relationship.STRENGTH_WEAK
                            rel1.confidence = 40

                        # 添加关系(避免重复)
                        if not self._is_duplicate_relationship(rel1):
                            self.relationships.append(rel1)
                            logger.debug(
                                f"发现共同字段关联: {rel1.from_table}.{rel1.from_field} <-> "
                                f"{rel1.to_table}.{rel1.to_field} (字段: {field_name})"
                            )

    def _find_potential_relations(self, table_name: str, field: TableField) -> List[Relationship]:
        """查找字段可能的关系

        Args:
            table_name: 当前表名
            field: 当前字段

        Returns:
            可能的关系列表
        """
        relations = []
        field_name = field.name.lower()

        # 模式1: user_id -> users.id
        id_pattern = r'^(\w+)_id$'
        match = re.match(id_pattern, field_name)
        if match:
            ref_table_singular = match.group(1)
            # 尝试单数和复数形式
            potential_tables = [
                ref_table_singular,
                ref_table_singular + 's',  # user -> users
                ref_table_singular + 'es',  # class -> classes
            ]

            for potential_table in potential_tables:
                if potential_table in self.table_index:
                    target_table = self.table_index[potential_table]

                    # 查找目标表的主键或 id 字段
                    target_field = self._find_primary_key_or_id(target_table)
                    if target_field:
                        rel = Relationship()
                        rel.from_table = table_name
                        rel.from_field = field.name
                        rel.to_table = target_table.name
                        rel.to_field = target_field.name

                        # 如果类型也匹配,置信度更高
                        if field.type == target_field.type:
                            rel.strength = Relationship.STRENGTH_MEDIUM
                            rel.confidence = 80
                        else:
                            rel.strength = Relationship.STRENGTH_WEAK
                            rel.confidence = 50

                        relations.append(rel)
                        break

        # 模式2: 相同字段名,不同表
        if field_name in self.field_index:
            for other_table_name, other_field in self.field_index[field_name]:
                # 跳过同一个表
                if other_table_name.lower() == table_name.lower():
                    continue

                # 如果是主键字段,可能是关系
                if other_field.is_primary_key:
                    rel = Relationship()
                    rel.from_table = table_name
                    rel.from_field = field.name
                    rel.to_table = other_table_name
                    rel.to_field = other_field.name

                    # 类型匹配
                    if field.type == other_field.type:
                        rel.strength = Relationship.STRENGTH_MEDIUM
                        rel.confidence = 60
                    else:
                        rel.strength = Relationship.STRENGTH_WEAK
                        rel.confidence = 30

                    relations.append(rel)

        return relations

    def _find_primary_key_or_id(self, table: TableDefinition) -> Optional[TableField]:
        """查找表的主键或 id 字段

        Args:
            table: 表定义

        Returns:
            主键字段,如果没有则返回 None
        """
        # 优先返回标记为主键的字段
        for field in table.fields:
            if field.is_primary_key:
                return field

        # 查找名为 id 的字段
        for field in table.fields:
            if field.name.lower() == 'id':
                return field

        return None

    def _is_duplicate_relationship(self, new_rel: Relationship) -> bool:
        """检查关系是否重复

        Args:
            new_rel: 新关系

        Returns:
            如果重复返回 True
        """
        for existing_rel in self.relationships:
            if (
                existing_rel.from_table.lower() == new_rel.from_table.lower() and
                existing_rel.from_field.lower() == new_rel.from_field.lower() and
                existing_rel.to_table.lower() == new_rel.to_table.lower() and
                existing_rel.to_field.lower() == new_rel.to_field.lower()
            ):
                return True
        return False

    def get_statistics(self) -> Dict:
        """获取关系统计信息

        Returns:
            统计信息字典
        """
        strong_count = sum(1 for rel in self.relationships if rel.strength == Relationship.STRENGTH_STRONG)
        medium_count = sum(1 for rel in self.relationships if rel.strength == Relationship.STRENGTH_MEDIUM)
        weak_count = sum(1 for rel in self.relationships if rel.strength == Relationship.STRENGTH_WEAK)

        return {
            "total": len(self.relationships),
            "strong": strong_count,
            "medium": medium_count,
            "weak": weak_count,
        }
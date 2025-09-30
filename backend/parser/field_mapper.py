"""字段映射模块

生成中英文字段映射,用于数据字典和文档生成
"""
import re
from typing import Dict, List
from backend.parser.sql_parser import TableDefinition
from backend.core.logger import logger


class FieldMapper:
    """字段映射生成器"""

    def __init__(self, tables: List[TableDefinition]):
        self.tables = tables
        self.mappings: Dict[str, Dict[str, str]] = {}

    def generate_mappings(self) -> Dict[str, Dict[str, str]]:
        """生成字段映射

        Returns:
            字段映射字典,格式: {table_name: {field_name: chinese_name}}
        """
        self.mappings = {}

        for table in self.tables:
            table_mappings = {}

            for field in table.fields:
                # 优先使用字段注释作为中文名
                if field.comment:
                    chinese_name = field.comment
                else:
                    # 根据字段名生成中文名
                    chinese_name = self._generate_chinese_name(field.name)

                table_mappings[field.name] = chinese_name

            self.mappings[table.name] = table_mappings

        logger.info(f"字段映射生成完成,共 {len(self.mappings)} 个表")
        return self.mappings

    def _generate_chinese_name(self, field_name: str) -> str:
        """根据英文字段名生成中文名(基于常见命名规则)

        Args:
            field_name: 英文字段名

        Returns:
            生成的中文名
        """
        # 常见字段名映射字典
        common_mappings = {
            'id': 'ID',
            'name': '名称',
            'title': '标题',
            'description': '描述',
            'content': '内容',
            'type': '类型',
            'status': '状态',
            'level': '级别',
            'order': '排序',
            'sort': '排序',
            'priority': '优先级',
            'remark': '备注',
            'note': '备注',
            'comment': '评论',
            'url': '链接',
            'link': '链接',
            'image': '图片',
            'avatar': '头像',
            'icon': '图标',
            'email': '邮箱',
            'phone': '电话',
            'mobile': '手机',
            'tel': '电话',
            'address': '地址',
            'code': '编码',
            'key': '键',
            'value': '值',
            'amount': '金额',
            'price': '价格',
            'quantity': '数量',
            'count': '数量',
            'total': '总计',
            'created_at': '创建时间',
            'updated_at': '更新时间',
            'deleted_at': '删除时间',
            'created_by': '创建人',
            'updated_by': '更新人',
            'deleted_by': '删除人',
            'create_time': '创建时间',
            'update_time': '更新时间',
            'delete_time': '删除时间',
            'is_deleted': '是否删除',
            'is_active': '是否激活',
            'is_enabled': '是否启用',
            'is_visible': '是否可见',
            'is_public': '是否公开',
            'is_default': '是否默认',
            'start_time': '开始时间',
            'end_time': '结束时间',
            'start_date': '开始日期',
            'end_date': '结束日期',
            'username': '用户名',
            'password': '密码',
            'token': '令牌',
            'salt': '盐值',
            'hash': '哈希值',
        }

        # 转换为小写
        field_lower = field_name.lower()

        # 精确匹配
        if field_lower in common_mappings:
            return common_mappings[field_lower]

        # 处理 _id 后缀 (例如: user_id -> 用户ID)
        if field_lower.endswith('_id'):
            base_name = field_lower[:-3]
            if base_name in common_mappings:
                return common_mappings[base_name] + 'ID'
            else:
                # 将下划线转换为空格并首字母大写
                return self._underscore_to_title(base_name) + 'ID'

        # 处理 is_ 前缀 (例如: is_active -> 是否激活)
        if field_lower.startswith('is_'):
            base_name = field_lower[3:]
            if field_lower in common_mappings:
                return common_mappings[field_lower]
            elif base_name in common_mappings:
                return '是否' + common_mappings[base_name]
            else:
                return '是否' + self._underscore_to_title(base_name)

        # 处理 has_ 前缀 (例如: has_permission -> 是否有权限)
        if field_lower.startswith('has_'):
            base_name = field_lower[4:]
            if base_name in common_mappings:
                return '是否有' + common_mappings[base_name]
            else:
                return '是否有' + self._underscore_to_title(base_name)

        # 处理复合字段名 (例如: user_name -> 用户名称)
        if '_' in field_lower:
            parts = field_lower.split('_')
            chinese_parts = []
            for part in parts:
                if part in common_mappings:
                    chinese_parts.append(common_mappings[part])
                else:
                    chinese_parts.append(part.capitalize())
            return ''.join(chinese_parts)

        # 默认:首字母大写
        return field_name.capitalize()

    def _underscore_to_title(self, text: str) -> str:
        """将下划线分隔的文本转换为标题形式

        Args:
            text: 下划线分隔的文本

        Returns:
            标题形式文本
        """
        parts = text.split('_')
        return ' '.join(word.capitalize() for word in parts)

    def get_table_mapping(self, table_name: str) -> Dict[str, str]:
        """获取指定表的字段映射

        Args:
            table_name: 表名

        Returns:
            字段映射字典
        """
        return self.mappings.get(table_name, {})
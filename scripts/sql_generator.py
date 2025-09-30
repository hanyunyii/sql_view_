#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库建表语句生成器 - 支持MySQL和Oracle
"""

import json
import re
from typing import Dict, List, Any

class SQLGenerator:
    def __init__(self):
        # Oracle到MySQL数据类型映射
        self.oracle_to_mysql_types = {
            'VARCHAR2': 'VARCHAR',
            'NUMBER': 'DECIMAL',
            'DATE': 'DATETIME',
            'BLOB': 'LONGBLOB',
            'CLOB': 'LONGTEXT',
            'CHAR': 'CHAR'
        }

    def oracle_to_mysql_type(self, oracle_type: str) -> str:
        """将Oracle数据类型转换为MySQL数据类型"""
        # 处理带长度的类型，如 VARCHAR2(32 BYTE)
        base_type = oracle_type.split('(')[0].upper()

        if base_type in self.oracle_to_mysql_types:
            mysql_base_type = self.oracle_to_mysql_types[base_type]

            # 保留长度和精度信息
            if '(' in oracle_type:
                length_part = oracle_type[oracle_type.find('('):]
                # 移除BYTE或CHAR关键字
                length_part = re.sub(r'\s*(BYTE|CHAR)\s*', '', length_part)

                # 特殊处理NUMBER类型
                if base_type == 'NUMBER':
                    if length_part == '()' or length_part == '(*)':
                        return 'DECIMAL(65,30)'  # MySQL最大精度
                    else:
                        # 保持原有精度
                        return f'DECIMAL{length_part}'
                else:
                    return f'{mysql_base_type}{length_part}'
            else:
                # 没有长度信息的类型
                if base_type == 'NUMBER':
                    return 'DECIMAL(65,30)'
                return mysql_base_type

        return oracle_type  # 如果找不到映射，保持原类型

    def generate_mysql_create_table(self, table_info: Dict[str, Any], use_english_names: bool = False) -> str:
        """生成MySQL建表语句"""

        if use_english_names:
            table_name = table_info.get('english_name', table_info['name'])
            table_comment = f"English version of {table_info['comment']}"
        else:
            table_name = table_info['name']
            table_comment = table_info['comment']

        sql_lines = []
        sql_lines.append(f"-- {table_comment}")
        sql_lines.append(f"CREATE TABLE `{table_name}` (")

        field_definitions = []
        primary_keys = []

        for field in table_info['fields']:
            if use_english_names:
                field_name = field.get('name', field.get('chinese_name', ''))
                if field.get('chinese_name'):
                    field_comment = f"{field['comment']} (原字段: {field['chinese_name']})"
                else:
                    field_comment = field['comment']
            else:
                field_name = field['name']
                field_comment = field['comment']

            # 转换数据类型
            mysql_type = self.oracle_to_mysql_type(field['type'])

            # 构建字段定义
            field_def = f"  `{field_name}` {mysql_type}"

            # 添加约束
            if field['is_not_null']:
                field_def += " NOT NULL"

            if field['default_value']:
                if field['default_value'].isdigit():
                    field_def += f" DEFAULT {field['default_value']}"
                else:
                    field_def += f" DEFAULT '{field['default_value']}'"

            # 添加注释
            if field_comment:
                escaped_comment = field_comment.replace("'", "\\'")
                field_def += f" COMMENT '{escaped_comment}'"

            field_definitions.append(field_def)

            # 收集主键
            if field['is_primary']:
                primary_keys.append(field_name)

        # 添加字段定义（添加逗号分隔）
        for i, field_def in enumerate(field_definitions):
            if i < len(field_definitions) - 1 or primary_keys:  # 非最后一个字段或有主键时添加逗号
                sql_lines.append(field_def + ",")
            else:
                sql_lines.append(field_def)

        # 添加主键约束
        if primary_keys:
            pk_fields = "`, `".join(primary_keys)
            sql_lines.append(f"  PRIMARY KEY (`{pk_fields}`)")

        escaped_table_comment = table_comment.replace("'", "\\'")
        sql_lines.append(f") ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci COMMENT='{escaped_table_comment}';")
        sql_lines.append("")

        return "\n".join(sql_lines)

    def generate_oracle_create_table(self, table_info: Dict[str, Any], use_english_names: bool = False) -> str:
        """生成Oracle建表语句"""

        if use_english_names:
            table_name = table_info.get('english_name', table_info['name'])
            table_comment = f"English version of {table_info['comment']}"
        else:
            table_name = table_info['name']
            table_comment = table_info['comment']

        sql_lines = []
        sql_lines.append(f"-- {table_comment}")
        sql_lines.append(f"CREATE TABLE \"{table_name}\" (")

        field_definitions = []
        primary_keys = []
        comments = []

        for field in table_info['fields']:
            if use_english_names:
                field_name = field.get('name', field.get('chinese_name', ''))
                if field.get('chinese_name'):
                    field_comment = f"{field['comment']} (原字段: {field['chinese_name']})"
                else:
                    field_comment = field['comment']
            else:
                field_name = field['name']
                field_comment = field['comment']

            # 构建字段定义
            field_def = f"  \"{field_name}\" {field['type']}"

            # 添加约束
            if field['is_not_null']:
                field_def += " NOT NULL"

            if field['default_value']:
                if field['default_value'].isdigit():
                    field_def += f" DEFAULT {field['default_value']}"
                else:
                    field_def += f" DEFAULT '{field['default_value']}'"

            field_definitions.append(field_def)

            # 收集主键
            if field['is_primary']:
                primary_keys.append(field_name)

            # 收集字段注释
            if field_comment:
                escaped_field_comment = field_comment.replace("'", "''")
                comments.append(f"COMMENT ON COLUMN \"{table_name}\".\"{field_name}\" IS '{escaped_field_comment}';")

        # 添加字段定义
        sql_lines.extend([def_line + "," for def_line in field_definitions[:-1]])
        sql_lines.append(field_definitions[-1])  # 最后一个字段不加逗号

        # 添加主键约束
        if primary_keys:
            pk_fields = "\", \"".join(primary_keys)
            sql_lines.append(f"  CONSTRAINT \"PK_{table_name}\" PRIMARY KEY (\"{pk_fields}\")")

        sql_lines.append(");")
        sql_lines.append("")

        # 添加表注释
        escaped_table_comment = table_comment.replace("'", "''")
        sql_lines.append(f"COMMENT ON TABLE \"{table_name}\" IS '{escaped_table_comment}';")
        sql_lines.append("")

        # 添加字段注释
        sql_lines.extend(comments)
        sql_lines.append("")

        return "\n".join(sql_lines)

    def generate_all_tables_sql(self, database_data: Dict[str, Any], field_mapping_data: Dict[str, Any] = None,
                              db_type: str = 'mysql', use_english_names: bool = False) -> str:
        """生成所有表的建表语句"""

        sql_lines = []

        # 添加文件头注释
        db_name = database_data['database']
        lang_suffix = "（英文版）" if use_english_names else ""

        sql_lines.append(f"/*")
        sql_lines.append(f" * {db_name} 数据库建表脚本{lang_suffix}")
        sql_lines.append(f" * 数据库类型: {db_type.upper()}")
        sql_lines.append(f" * 生成时间: {self.get_current_time()}")
        sql_lines.append(f" * 表总数: {len(database_data['tables'])}")
        if use_english_names:
            sql_lines.append(f" * 字段命名: 英文命名风格")
        sql_lines.append(f" */")
        sql_lines.append("")

        # 数据库级别的设置
        if db_type.lower() == 'mysql':
            sql_lines.append("SET NAMES utf8mb4;")
            sql_lines.append("SET FOREIGN_KEY_CHECKS = 0;")
            sql_lines.append("")

        # 生成各表的建表语句
        tables_to_process = database_data['tables']
        if use_english_names and field_mapping_data:
            tables_to_process = field_mapping_data['tables_english']

        for table_name, table_info in tables_to_process.items():
            if db_type.lower() == 'mysql':
                table_sql = self.generate_mysql_create_table(table_info, use_english_names)
            else:  # oracle
                table_sql = self.generate_oracle_create_table(table_info, use_english_names)

            sql_lines.append(table_sql)

        # 结尾设置
        if db_type.lower() == 'mysql':
            sql_lines.append("SET FOREIGN_KEY_CHECKS = 1;")

        return "\n".join(sql_lines)

    def get_current_time(self) -> str:
        """获取当前时间字符串"""
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def main():
    print("正在生成数据库建表语句...")

    # 读取数据库结构
    with open('/Users/qihe/apps/codes/e_e/database_structure.json', 'r', encoding='utf-8') as f:
        database_data = json.load(f)

    # 读取字段映射
    with open('/Users/qihe/apps/codes/e_e/field_mapping.json', 'r', encoding='utf-8') as f:
        field_mapping_data = json.load(f)

    generator = SQLGenerator()

    # 生成MySQL脚本（中文版）
    mysql_chinese_sql = generator.generate_all_tables_sql(
        database_data, field_mapping_data, 'mysql', False
    )
    with open('/Users/qihe/apps/codes/e_e/mysql_chinese_schema.sql', 'w', encoding='utf-8') as f:
        f.write(mysql_chinese_sql)

    # 生成MySQL脚本（英文版）
    mysql_english_sql = generator.generate_all_tables_sql(
        database_data, field_mapping_data, 'mysql', True
    )
    with open('/Users/qihe/apps/codes/e_e/mysql_english_schema.sql', 'w', encoding='utf-8') as f:
        f.write(mysql_english_sql)

    # 生成Oracle脚本（中文版）
    oracle_chinese_sql = generator.generate_all_tables_sql(
        database_data, field_mapping_data, 'oracle', False
    )
    with open('/Users/qihe/apps/codes/e_e/oracle_chinese_schema.sql', 'w', encoding='utf-8') as f:
        f.write(oracle_chinese_sql)

    # 生成Oracle脚本（英文版）
    oracle_english_sql = generator.generate_all_tables_sql(
        database_data, field_mapping_data, 'oracle', True
    )
    with open('/Users/qihe/apps/codes/e_e/oracle_english_schema.sql', 'w', encoding='utf-8') as f:
        f.write(oracle_english_sql)

    print("建表语句生成完成！")
    print("生成的文件：")
    print("- mysql_chinese_schema.sql (MySQL中文版)")
    print("- mysql_english_schema.sql (MySQL英文版)")
    print("- oracle_chinese_schema.sql (Oracle中文版)")
    print("- oracle_english_schema.sql (Oracle英文版)")

if __name__ == "__main__":
    main()
"""SQL 解析器核心模块

使用 sqlparse 和 sqlglot 解析 CREATE TABLE 语句,提取表结构信息
"""
import re
from typing import List, Dict, Optional
import sqlparse
from sqlparse.sql import Statement, Token, Identifier, Function, Parenthesis
from sqlparse.tokens import Keyword, Punctuation, Name, Whitespace
from backend.core.logger import logger


class TableField:
    """表字段定义"""

    def __init__(self):
        self.name: str = ""
        self.type: str = ""
        self.length: Optional[int] = None
        self.nullable: bool = True
        self.default: Optional[str] = None
        self.comment: Optional[str] = None
        self.is_primary_key: bool = False
        self.is_foreign_key: bool = False
        self.foreign_table: Optional[str] = None
        self.foreign_field: Optional[str] = None

    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "name": self.name,
            "type": self.type,
            "length": self.length,
            "nullable": self.nullable,
            "default": self.default,
            "comment": self.comment,
            "is_primary_key": self.is_primary_key,
            "is_foreign_key": self.is_foreign_key,
            "foreign_table": self.foreign_table,
            "foreign_field": self.foreign_field,
        }


class TableDefinition:
    """表定义"""

    def __init__(self):
        self.name: str = ""
        self.comment: Optional[str] = None
        self.fields: List[TableField] = []
        self.primary_keys: List[str] = []
        self.indexes: List[Dict] = []
        self.engine: Optional[str] = None
        self.charset: Optional[str] = None

    def to_dict(self) -> Dict:
        """转换为字典"""
        return {
            "name": self.name,
            "comment": self.comment,
            "fields": [field.to_dict() for field in self.fields],
            "primary_keys": self.primary_keys,
            "indexes": self.indexes,
            "engine": self.engine,
            "charset": self.charset,
        }


class SQLParser:
    """SQL 解析器"""

    def __init__(self):
        self.tables: List[TableDefinition] = []

    def parse_file(self, file_path: str) -> List[TableDefinition]:
        """解析 SQL 文件

        Args:
            file_path: SQL 文件路径

        Returns:
            表定义列表
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                sql_content = f.read()

            return self.parse_sql(sql_content)
        except Exception as e:
            logger.error(f"解析 SQL 文件失败: {file_path}, 错误: {str(e)}")
            raise

    def parse_sql(self, sql_content: str) -> List[TableDefinition]:
        """解析 SQL 内容

        Args:
            sql_content: SQL 内容字符串

        Returns:
            表定义列表
        """
        self.tables = []
        table_comments = {}  # 存储表注释 {table_name: comment}
        field_comments = {}  # 存储字段注释 {table_name: {field_name: comment}}

        # 使用 sqlparse 分割 SQL 语句
        statements = sqlparse.parse(sql_content)

        # 第一遍:解析 CREATE TABLE 语句
        for statement in statements:
            if self._is_create_table(statement):
                table = self._parse_create_table(statement)
                if table:
                    self.tables.append(table)
                    logger.info(f"解析表: {table.name}, 字段数: {len(table.fields)}")

        # 第二遍:解析 COMMENT 语句(Oracle 风格)
        for statement in statements:
            comment_info = self._parse_comment_statement(statement)
            if comment_info:
                if comment_info['type'] == 'table':
                    table_comments[comment_info['table']] = comment_info['comment']
                elif comment_info['type'] == 'column':
                    if comment_info['table'] not in field_comments:
                        field_comments[comment_info['table']] = {}
                    field_comments[comment_info['table']][comment_info['column']] = comment_info['comment']

        logger.debug(f"解析到 {len(table_comments)} 个表注释")
        logger.debug(f"解析到 {len(field_comments)} 个表的字段注释")

        # 应用注释到表定义(使用不区分大小写的匹配)
        for table in self.tables:
            # 查找表注释(不区分大小写)
            table_name_lower = table.name.lower()
            for comment_table_name, comment in table_comments.items():
                if comment_table_name.lower() == table_name_lower:
                    table.comment = comment
                    break

            # 查找字段注释(不区分大小写)
            for comment_table_name, fields in field_comments.items():
                if comment_table_name.lower() == table_name_lower:
                    for field in table.fields:
                        field_name_lower = field.name.lower()
                        for comment_field_name, comment in fields.items():
                            if comment_field_name.lower() == field_name_lower:
                                field.comment = comment
                                break
                    break

        logger.info(f"SQL 解析完成,共解析 {len(self.tables)} 个表")
        return self.tables

    def _is_create_table(self, statement: Statement) -> bool:
        """判断是否是 CREATE TABLE 语句"""
        # 使用 sqlparse 的 get_type 方法更可靠
        stmt_type = statement.get_type()
        if stmt_type != 'CREATE':
            return False

        # 检查是否包含 TABLE 关键字
        tokens = [t for t in statement.tokens if not t.is_whitespace]
        for token in tokens:
            if token.ttype is Keyword and token.value.upper() == 'TABLE':
                return True

        return False

    def _parse_create_table(self, statement: Statement) -> Optional[TableDefinition]:
        """解析 CREATE TABLE 语句"""
        try:
            table = TableDefinition()

            # 获取表名
            table.name = self._extract_table_name(statement)
            if not table.name:
                return None

            # 获取字段定义
            field_definitions = self._extract_field_definitions(statement)
            if field_definitions:
                table.fields = self._parse_fields(field_definitions)

            # 提取主键
            table.primary_keys = self._extract_primary_keys(field_definitions)

            # 标记主键字段
            for field in table.fields:
                if field.name in table.primary_keys:
                    field.is_primary_key = True

            # 提取表级注释
            table.comment = self._extract_table_comment(statement)

            # 提取表引擎和字符集
            table.engine = self._extract_engine(statement)
            table.charset = self._extract_charset(statement)

            return table
        except Exception as e:
            logger.error(f"解析 CREATE TABLE 语句失败: {str(e)}")
            return None

    def _extract_table_name(self, statement: Statement) -> Optional[str]:
        """提取表名"""
        tokens = [t for t in statement.tokens if not t.is_whitespace]

        for i, token in enumerate(tokens):
            if token.ttype is Keyword and token.value.upper() == 'TABLE':
                # 下一个非空白 token 应该是表名
                for j in range(i + 1, len(tokens)):
                    next_token = tokens[j]
                    if next_token.ttype in (Name, Name.Builtin):
                        return self._clean_identifier(next_token.value)
                    elif isinstance(next_token, Identifier):
                        # 处理 schema.table 格式
                        real_name = next_token.get_real_name()
                        if real_name:
                            return self._clean_identifier(real_name)
                        return self._clean_identifier(next_token.get_name())
                    elif not next_token.is_whitespace:
                        # 尝试从 token 值中提取
                        name = self._clean_identifier(next_token.value)
                        if name and not name.upper() in ('IF', 'NOT', 'EXISTS'):
                            # 处理 "SCHEMA"."TABLE" 格式
                            if '.' in name:
                                parts = name.split('.')
                                return self._clean_identifier(parts[-1])
                            return name

        return None

    def _extract_field_definitions(self, statement: Statement) -> Optional[str]:
        """提取字段定义部分"""
        # 找到 TABLE 关键字后的第一个包含括号的 token
        found_table = False
        for token in statement.tokens:
            if token.ttype is Keyword and token.value.upper() == 'TABLE':
                found_table = True
                continue

            if found_table:
                # 检查是否是 Parenthesis 或包含括号的 Identifier
                content = None
                if isinstance(token, Parenthesis):
                    content = token.value[1:-1].strip()
                elif isinstance(token, Identifier) and '(' in token.value:
                    # 提取括号内的内容
                    start_idx = token.value.find('(')
                    end_idx = token.value.rfind(')')
                    if start_idx >= 0 and end_idx > start_idx:
                        content = token.value[start_idx + 1:end_idx].strip()

                if content:
                    # Oracle SQL 可能包含 LOGGING, NOCOMPRESS, PCTFREE 等关键字,在字段定义之后
                    # 我们需要在遇到这些关键字时停止
                    oracle_storage_keywords = [
                        'LOGGING', 'NOLOGGING', 'NOCOMPRESS', 'COMPRESS',
                        'PCTFREE', 'PCTUSED', 'INITRANS', 'MAXTRANS',
                        'STORAGE', 'TABLESPACE', 'PARALLEL', 'NOCACHE', 'CACHE',
                        'DISABLE ROW MOVEMENT', 'ENABLE ROW MOVEMENT'
                    ]

                    # 尝试移除 Oracle 特有的存储参数部分
                    for keyword in oracle_storage_keywords:
                        if keyword in content.upper():
                            # 找到第一个出现的位置
                            idx = content.upper().find(keyword)
                            if idx > 0:
                                content = content[:idx].strip()
                                break

                    return content

        return None

    def _parse_fields(self, field_definitions: str) -> List[TableField]:
        """解析字段定义"""
        fields = []

        # 按逗号分割字段定义(注意处理括号内的逗号)
        field_strs = self._split_field_definitions(field_definitions)

        for field_str in field_strs:
            field_str = field_str.strip()

            # 跳过约束定义
            if self._is_constraint_definition(field_str):
                continue

            # 解析单个字段
            field = self._parse_single_field(field_str)
            if field:
                fields.append(field)

        return fields

    def _split_field_definitions(self, definitions: str) -> List[str]:
        """智能分割字段定义(处理括号内的逗号)"""
        result = []
        current = ""
        paren_depth = 0

        for char in definitions:
            if char == '(':
                paren_depth += 1
                current += char
            elif char == ')':
                paren_depth -= 1
                current += char
            elif char == ',' and paren_depth == 0:
                if current.strip():
                    result.append(current.strip())
                current = ""
            else:
                current += char

        if current.strip():
            result.append(current.strip())

        return result

    def _is_constraint_definition(self, field_str: str) -> bool:
        """判断是否是约束定义"""
        upper_str = field_str.upper()
        constraint_keywords = [
            'PRIMARY KEY', 'FOREIGN KEY', 'UNIQUE', 'CHECK',
            'CONSTRAINT', 'KEY ', 'INDEX '
        ]
        return any(keyword in upper_str for keyword in constraint_keywords)

    def _parse_single_field(self, field_str: str) -> Optional[TableField]:
        """解析单个字段定义

        支持多种数据库格式:
        - MySQL: `field_name` TYPE(length) [NOT NULL] [DEFAULT value] [COMMENT 'comment']
        - Oracle: "FIELD_NAME" TYPE(length) [NOT NULL] [DEFAULT value]
        - PostgreSQL: field_name TYPE(length) [NOT NULL] [DEFAULT value]
        - SQL Server: [field_name] TYPE(length) [NOT NULL] [DEFAULT value]
        """
        try:
            field = TableField()

            # 提取字段名 (支持多种引号格式: ``, "", [], 或无引号)
            # 匹配: `name`, "name", [name], name
            name_match = re.match(r'^\s*["`\[]?(\w+)["`\]]?\s+', field_str)
            if not name_match:
                return None
            field.name = name_match.group(1)

            # 提取字段类型和长度
            # 支持的格式:
            # - NUMBER(18,0), DECIMAL(10,2)
            # - VARCHAR2(32 CHAR), VARCHAR(255)
            # - NVARCHAR(MAX), VARCHAR(max)
            # - INT, DATE, TIMESTAMP, TEXT
            # - SERIAL, BIGSERIAL (PostgreSQL)
            type_match = re.search(
                r'\s+([A-Z][A-Z0-9_]*)\s*(?:\(([^)]+)\))?',
                field_str,
                re.IGNORECASE
            )
            if type_match:
                field.type = type_match.group(1).upper()
                if type_match.group(2):
                    # 提取长度参数
                    length_str = type_match.group(2).strip()

                    # 处理特殊值 MAX (SQL Server)
                    if length_str.upper() == 'MAX':
                        field.length = None
                    else:
                        # 尝试提取第一个数字 (处理 "18,0" 或 "32 CHAR" 格式)
                        length_num_match = re.match(r'(\d+)', length_str)
                        if length_num_match:
                            try:
                                field.length = int(length_num_match.group(1))
                            except:
                                pass

            # 检查 NOT NULL (支持所有数据库)
            field.nullable = 'NOT NULL' not in field_str.upper()

            # 提取默认值 (支持多种格式)
            # - DEFAULT 1
            # - DEFAULT 'value'
            # - DEFAULT CURRENT_TIMESTAMP
            # - DEFAULT GETDATE() (SQL Server)
            # - DEFAULT NOW() (PostgreSQL)
            default_match = re.search(
                r"DEFAULT\s+([^,\n]+?)(?:\s+(?:NOT\s+NULL|NULL|COMMENT|PRIMARY|UNIQUE|CHECK|REFERENCES)|$)",
                field_str,
                re.IGNORECASE
            )
            if default_match:
                default_value = default_match.group(1).strip()
                # 移除首尾引号
                field.default = default_value.strip('\'"')

            # 提取注释 (支持多种格式)
            # 1. MySQL 风格: COMMENT 'comment'
            comment_match = re.search(r"COMMENT\s+['\"]([^'\"]+)['\"]", field_str, re.IGNORECASE)
            if comment_match:
                field.comment = comment_match.group(1)
            else:
                # 2. 单引号注释风格 (Oracle): 'comment' 在行末
                # 匹配最后一个单引号包围的内容
                quote_comment_match = re.search(r"['\"]([^'\"]+)['\"](?:\s*;?\s*)$", field_str)
                if quote_comment_match:
                    # 确保不是类型定义中的引号（如 DEFAULT 'value'）
                    # 如果前面有 DEFAULT 关键字，则不是注释
                    potential_comment = quote_comment_match.group(1)
                    before_match = field_str[:quote_comment_match.start()]
                    if 'DEFAULT' not in before_match.upper().split()[-3:]:  # 检查前3个单词
                        field.comment = potential_comment

            # 检查是否是自增字段 (支持多种数据库)
            # - MySQL: AUTO_INCREMENT
            # - PostgreSQL: SERIAL, BIGSERIAL
            # - SQL Server: IDENTITY
            # - Oracle: 一般通过 SEQUENCE 实现,不在字段定义中
            if any(keyword in field_str.upper() for keyword in ['AUTO_INCREMENT', 'SERIAL', 'IDENTITY']):
                if not field.default:
                    field.default = 'AUTO_INCREMENT'

            return field
        except Exception as e:
            logger.warning(f"解析字段失败: {field_str}, 错误: {str(e)}")
            return None

    def _extract_primary_keys(self, field_definitions: str) -> List[str]:
        """提取主键字段"""
        primary_keys = []

        if not field_definitions:
            return primary_keys

        # 查找 PRIMARY KEY 定义
        primary_key_pattern = r'PRIMARY\s+KEY\s*\(([^)]+)\)'
        matches = re.finditer(primary_key_pattern, field_definitions, re.IGNORECASE)

        for match in matches:
            keys_str = match.group(1)
            # 提取字段名
            keys = re.findall(r'`?(\w+)`?', keys_str)
            primary_keys.extend(keys)

        return primary_keys

    def _extract_table_comment(self, statement: Statement) -> Optional[str]:
        """提取表注释"""
        sql_text = statement.value
        comment_match = re.search(r"COMMENT\s*=?\s*['\"]([^'\"]+)['\"]", sql_text, re.IGNORECASE)
        if comment_match:
            return comment_match.group(1)
        return None

    def _extract_engine(self, statement: Statement) -> Optional[str]:
        """提取存储引擎"""
        sql_text = statement.value
        engine_match = re.search(r"ENGINE\s*=\s*(\w+)", sql_text, re.IGNORECASE)
        if engine_match:
            return engine_match.group(1)
        return None

    def _extract_charset(self, statement: Statement) -> Optional[str]:
        """提取字符集"""
        sql_text = statement.value
        charset_match = re.search(r"CHARSET\s*=\s*(\w+)", sql_text, re.IGNORECASE)
        if charset_match:
            return charset_match.group(1)
        return None

    def _clean_identifier(self, identifier: str) -> str:
        """清理标识符(去掉反引号、引号、方括号等)

        支持多种数据库的标识符格式:
        - MySQL: `identifier`
        - Oracle/PostgreSQL: "identifier"
        - SQL Server: [identifier]
        - 无引号: identifier
        """
        return identifier.strip('`"\'[] ')

    def _parse_comment_statement(self, statement: Statement) -> Optional[Dict]:
        """解析 COMMENT 语句 (支持多种数据库)

        支持的格式:
        - Oracle/PostgreSQL: COMMENT ON TABLE "SCHEMA"."TABLE" IS '表注释';
        - Oracle/PostgreSQL: COMMENT ON COLUMN "SCHEMA"."TABLE"."COLUMN" IS '字段注释';
        - SQL Server: EXEC sp_addextendedproperty ... (通过存储过程,较复杂,暂不支持)
        """
        sql_text = statement.value.strip().upper()

        if not sql_text.startswith('COMMENT ON'):
            return None

        try:
            # 判断是表注释还是字段注释
            if 'COMMENT ON TABLE' in sql_text:
                # 提取表名和注释
                # 支持格式:
                # - COMMENT ON TABLE "schema"."table" IS 'comment';
                # - COMMENT ON TABLE table IS 'comment';
                # - COMMENT ON TABLE [table] IS 'comment'; (SQL Server 虽然不用这个语法,但兼容)

                # 尝试带 schema 的格式
                match = re.search(
                    r'COMMENT\s+ON\s+TABLE\s+["\'\[]?(\w+)["\'\]]?\.["\'\[]?(\w+)["\'\]]?\s+IS\s+["\']([^"\']+)["\']',
                    statement.value,
                    re.IGNORECASE
                )
                if not match:
                    # 尝试不带 schema 的格式
                    match = re.search(
                        r'COMMENT\s+ON\s+TABLE\s+["\'\[]?(\w+)["\'\]]?\s+IS\s+["\']([^"\']+)["\']',
                        statement.value,
                        re.IGNORECASE
                    )
                    if match:
                        return {
                            'type': 'table',
                            'table': match.group(1),
                            'comment': match.group(2)
                        }
                else:
                    return {
                        'type': 'table',
                        'table': match.group(2),  # 表名
                        'comment': match.group(3)
                    }

            elif 'COMMENT ON COLUMN' in sql_text:
                # 提取字段名和注释
                # 支持格式:
                # - COMMENT ON COLUMN "schema"."table"."column" IS 'comment';
                # - COMMENT ON COLUMN table.column IS 'comment';

                # 尝试带 schema 的格式 (schema.table.column)
                match = re.search(
                    r'COMMENT\s+ON\s+COLUMN\s+["\'\[]?(\w+)["\'\]]?\.["\'\[]?(\w+)["\'\]]?\.["\'\[]?(\w+)["\'\]]?\s+IS\s+["\']([^"\']+)["\']',
                    statement.value,
                    re.IGNORECASE
                )
                if match:
                    return {
                        'type': 'column',
                        'table': match.group(2),  # 表名
                        'column': match.group(3),  # 字段名
                        'comment': match.group(4)
                    }
                else:
                    # 尝试不带 schema 的格式 (table.column)
                    match = re.search(
                        r'COMMENT\s+ON\s+COLUMN\s+["\'\[]?(\w+)["\'\]]?\.["\'\[]?(\w+)["\'\]]?\s+IS\s+["\']([^"\']+)["\']',
                        statement.value,
                        re.IGNORECASE
                    )
                    if match:
                        return {
                            'type': 'column',
                            'table': match.group(1),  # 表名
                            'column': match.group(2),  # 字段名
                            'comment': match.group(3)
                        }

        except Exception as e:
            logger.warning(f"解析 COMMENT 语句失败: {str(e)}")

        return None
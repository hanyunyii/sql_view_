"""测试注释解析"""
import sqlparse

# 测试 COMMENT 语句
sql = 'COMMENT ON COLUMN "YGTNEW"."YGT_KSXX"."KSBM" IS \'科室编码\';'

statements = sqlparse.parse(sql)
statement = statements[0]

print(f"语句类型: {statement.get_type()}")
print(f"语句内容: {statement.value}")

# 测试解析逻辑
from backend.parser.sql_parser import SQLParser

parser = SQLParser()
result = parser._parse_comment_statement(statement)
print(f"\n解析结果: {result}")
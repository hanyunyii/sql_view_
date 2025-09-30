"""测试注释解析和应用"""
from backend.parser.sql_parser import SQLParser

# 使用测试文件
sql_file = "storage/sql/project_4_20250930_112010_53c4dca7.sql"

parser = SQLParser()
tables = parser.parse_file(sql_file)

# 检查第一个表的注释
if tables:
    table = tables[0]
    print(f"表名: {table.name}")
    print(f"表注释: {table.comment}")
    print(f"\n前5个字段:")
    for field in table.fields[:5]:
        print(f"  {field.name}: {field.comment}")
"""测试 SQL 解析器"""
from backend.parser.sql_parser import SQLParser

# 测试文件
sql_file = "storage/sql/project_4_20250930_112010_53c4dca7.sql"

parser = SQLParser()

try:
    tables = parser.parse_file(sql_file)
    print(f"解析到 {len(tables)} 个表:")
    for table in tables:
        print(f"  - {table.name}: {len(table.fields)} 个字段, 注释: {table.comment}")
        for field in table.fields[:3]:  # 只打印前3个字段
            print(f"    * {field.name} ({field.type}): {field.comment}")
except Exception as e:
    print(f"解析失败: {e}")
    import traceback
    traceback.print_exc()
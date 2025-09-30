"""调试 SQL 解析器"""
import sqlparse

# 读取文件
with open("storage/sql/project_4_20250930_112010_53c4dca7.sql", 'r', encoding='utf-8') as f:
    sql_content = f.read()

# 解析语句
statements = sqlparse.parse(sql_content)
print(f"共 {len(statements)} 条语句\n")

# 检查前10条语句
for i, statement in enumerate(statements[:10]):
    print(f"=== 语句 {i+1} ===")
    print(f"类型: {statement.get_type()}")
    print(f"前100个字符: {str(statement)[:100]}")

    # 检查 token
    tokens = [t for t in statement.tokens if not t.is_whitespace]
    if len(tokens) >= 2:
        print(f"前2个 token: {tokens[0].value} ({tokens[0].ttype}), {tokens[1].value} ({tokens[1].ttype})")
    print()
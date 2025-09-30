"""测试字段提取"""
import sqlparse

# 读取一个简单的 CREATE TABLE 语句
sql = """
CREATE TABLE "YGTNEW"."YGT_KSXX" (
  "ID" NUMBER(18,0) NOT NULL,
  "KSBM" VARCHAR2(32 CHAR) NOT NULL,
  "KSMC" VARCHAR2(64 CHAR) NOT NULL
)
LOGGING
NOCOMPRESS
PCTFREE 10;
"""

statements = sqlparse.parse(sql)
statement = statements[0]

print("完整语句:")
print(statement)
print("\n=== Tokens ===")

for i, token in enumerate(statement.tokens):
    if isinstance(token, sqlparse.sql.Parenthesis):
        print(f"\nToken {i}: Parenthesis")
        print(f"内容: {token.value[:200]}")
    else:
        print(f"\nToken {i}: {type(token).__name__}")
        print(f"Value: {repr(token.value[:50] if len(token.value) > 50 else token.value)}")
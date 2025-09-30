"""清理数据库中的旧 analysis 记录"""
import pymysql

# 连接数据库
conn = pymysql.connect(
    host='8.138.227.16',
    port=3306,
    user='root',
    password='jqh777',
    database='sql_view',
    charset='utf8mb4'
)

try:
    with conn.cursor() as cursor:
        # 删除所有 analysis 记录
        cursor.execute("DELETE FROM analyses;")
        conn.commit()
        print(f"成功清理 analyses 表")
finally:
    conn.close()
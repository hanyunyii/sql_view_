#!/usr/bin/env python3
"""测试数据库连接"""
import sys
sys.path.insert(0, '/Users/qihe/apps/codes/sql_view')

from backend.core.database import engine
from sqlalchemy import text

def test_connection():
    """测试数据库连接"""
    try:
        with engine.connect() as conn:
            result = conn.execute(text("SELECT DATABASE()"))
            db_name = result.scalar()
            print(f"✓ 数据库连接成功！")
            print(f"✓ 当前数据库: {db_name}")

            # 检查表是否存在
            result = conn.execute(text("SHOW TABLES"))
            tables = [row[0] for row in result]
            print(f"✓ 已有表数量: {len(tables)}")
            if tables:
                print(f"✓ 表列表: {', '.join(tables)}")
            else:
                print("⚠ 数据库为空，需要先执行 scripts/init_db.sql 初始化")

            return True
    except Exception as e:
        print(f"✗ 数据库连接失败: {e}")
        return False

if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
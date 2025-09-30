#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
生成包含数据的完整HTML文件
"""

import json
import re

def generate_complete_html():
    """生成包含数据的完整HTML文件"""

    # 读取数据库结构数据
    with open('/Users/qihe/apps/codes/e_e/database_structure.json', 'r', encoding='utf-8') as f:
        db_data = json.load(f)

    # 读取字段映射数据
    with open('/Users/qihe/apps/codes/e_e/field_mapping.json', 'r', encoding='utf-8') as f:
        mapping_data = json.load(f)

    # 读取增强版HTML模板
    with open('/Users/qihe/apps/codes/e_e/enhanced_database_visualization.html', 'r', encoding='utf-8') as f:
        html_content = f.read()

    # 将JSON数据嵌入到HTML中
    db_json_data = json.dumps(db_data, ensure_ascii=False, indent=2)
    mapping_json_data = json.dumps(mapping_data, ensure_ascii=False, indent=2)

    # 替换数据库数据占位符
    html_content = html_content.replace(
        'databaseData = __DATABASE_DATA_PLACEHOLDER__;',
        f'databaseData = {db_json_data};'
    )

    # 添加字段映射数据
    html_content = html_content.replace(
        'let fieldMappingData;',
        f'let fieldMappingData = {mapping_json_data};'
    )

    # 生成增强版完整的HTML文件
    with open('/Users/qihe/apps/codes/e_e/ygt_database_enhanced.html', 'w', encoding='utf-8') as f:
        f.write(html_content)

    print("增强版HTML文件已生成：ygt_database_enhanced.html")
    print("功能特性：")
    print("- 分页显示所有关联关系")
    print("- 详细的关联原因和类型说明")
    print("- 关系强度分析（强/中/弱）")
    print("- 可按关系类型和强度过滤")
    print("- 🆕 中英文字段名切换功能")
    print("- 🆕 搜索结果智能排序和高亮")
    print("- 响应式设计，支持移动端")
    print("您可以直接在浏览器中打开这个文件查看完整的数据库结构可视化")

if __name__ == "__main__":
    generate_complete_html()
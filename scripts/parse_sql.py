#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
解析Oracle SQL文件，提取表结构信息
"""

import re
import json
from typing import Dict, List, Any

def parse_oracle_sql(sql_file_path: str) -> Dict[str, Any]:
    """解析Oracle SQL文件，提取表结构信息"""

    with open(sql_file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 存储所有表信息
    tables = {}

    # 匹配CREATE TABLE语句
    table_pattern = r'CREATE TABLE "YGT"\."(\w+)" \((.*?)\)\s*LOGGING'
    table_matches = re.finditer(table_pattern, content, re.DOTALL)

    for match in table_matches:
        table_name = match.group(1)
        table_definition = match.group(2)

        # 解析字段定义
        fields = parse_table_fields(table_definition)

        tables[table_name] = {
            'name': table_name,
            'fields': fields,
            'comment': '',  # 先初始化为空，后面会填充
        }

    # 提取表备注
    table_comment_pattern = r'COMMENT ON TABLE "YGT"\."(\w+)" IS \'([^\']*)\';'
    comment_matches = re.finditer(table_comment_pattern, content)

    for match in comment_matches:
        table_name = match.group(1)
        comment = match.group(2)
        if table_name in tables:
            tables[table_name]['comment'] = comment

    # 手动补充缺失的表注释
    missing_comments = {
        'YGT_TBHZJBXX': '患者基本信息表'
    }

    for table_name, comment in missing_comments.items():
        if table_name in tables and not tables[table_name]['comment']:
            tables[table_name]['comment'] = comment

    # 提取字段备注
    column_comment_pattern = r'COMMENT ON COLUMN "YGT"\."(\w+)"\."(\w+)" IS \'([^\']*)\';'
    column_comment_matches = re.finditer(column_comment_pattern, content)

    for match in column_comment_matches:
        table_name = match.group(1)
        column_name = match.group(2)
        comment = match.group(3)

        if table_name in tables:
            for field in tables[table_name]['fields']:
                if field['name'] == column_name:
                    field['comment'] = comment
                    break

    return tables

def parse_table_fields(table_definition: str) -> List[Dict[str, Any]]:
    """解析表字段定义"""
    fields = []

    # 分割字段定义
    lines = table_definition.strip().split('\n')

    for line in lines:
        line = line.strip()
        if not line or line.startswith('STORAGE') or line.startswith('PARALLEL'):
            continue

        # 解析字段定义：字段名 类型 约束
        if line.startswith('"') and not line.startswith('STORAGE'):
            # 移除结尾的逗号
            line = line.rstrip(',')

            # 使用正则表达式解析字段 - 支持VARCHAR2(32 BYTE)这样的类型
            field_pattern = r'"(\w+)"\s+([A-Z0-9]+(?:\(\d+(?:\s*,\s*\d+)?\s*(?:BYTE|CHAR)?\))?)\s*(.*)'
            match = re.match(field_pattern, line)

            if match:
                field_name = match.group(1)
                field_type = match.group(2).strip()
                constraints = match.group(3).strip() if match.group(3) else ''

                # 判断是否为主键或非空
                is_primary = 'PRIMARY KEY' in constraints
                is_not_null = 'NOT NULL' in constraints
                default_value = ''

                # 提取默认值
                default_match = re.search(r'DEFAULT\s+([^,\s]+)', constraints)
                if default_match:
                    default_value = default_match.group(1)

                fields.append({
                    'name': field_name,
                    'type': field_type,
                    'is_primary': is_primary,
                    'is_not_null': is_not_null,
                    'default_value': default_value,
                    'comment': ''  # 先初始化为空，后面会填充
                })

    return fields

def identify_relationships(tables: Dict[str, Any]) -> List[Dict[str, Any]]:
    """识别表之间的关系"""
    relationships = []

    # 定义关联字段的类型和权重
    relationship_patterns = {
        # 核心业务关联字段
        'HZJGNWYID': {'weight': 100, 'type': '患者标识', 'description': '患者机构内唯一标识符'},
        'SFZH': {'weight': 95, 'type': '身份认证', 'description': '身份证号码关联'},
        'YLJGMC': {'weight': 90, 'type': '机构关联', 'description': '医疗机构名称关联'},

        # 科室和医生关联
        'JZKSBM': {'weight': 85, 'type': '科室关联', 'description': '就诊科室编码关联'},
        'ZZYSBM': {'weight': 80, 'type': '医生关联', 'description': '主治医师编码关联'},
        'JZYSBM': {'weight': 75, 'type': '医生关联', 'description': '经治医师编码关联'},

        # 就诊流程关联
        'ZYLSH': {'weight': 70, 'type': '就诊流程', 'description': '住院流水号关联'},
        'MZLSH': {'weight': 70, 'type': '就诊流程', 'description': '门诊流水号关联'},
        'JZLSH': {'weight': 65, 'type': '就诊流程', 'description': '就诊流水号关联'},

        # 业务单据关联
        'CFLSH': {'weight': 60, 'type': '处方关联', 'description': '处方流水号关联'},
        'JYSQDH': {'weight': 55, 'type': '检验关联', 'description': '检验申请单号关联'},
        'JCBGBH': {'weight': 55, 'type': '检查关联', 'description': '检查报告编号关联'},

        # 基础数据关联
        'KSBM': {'weight': 50, 'type': '基础数据', 'description': '科室编码关联'},
        'YSBM': {'weight': 45, 'type': '基础数据', 'description': '医师编码关联'},
        'YPBM': {'weight': 40, 'type': '基础数据', 'description': '药品编码关联'},

        # 时间和状态关联
        'JZRQ': {'weight': 35, 'type': '时间关联', 'description': '就诊日期关联'},
        'STATUS': {'weight': 20, 'type': '状态关联', 'description': '状态字段关联'},
        'SEND_STATUS': {'weight': 15, 'type': '状态关联', 'description': '推送状态关联'},
    }

    # 收集所有字段信息
    all_fields = {}
    for table_name, table_info in tables.items():
        for field in table_info['fields']:
            field_name = field['name']
            if field_name not in all_fields:
                all_fields[field_name] = []
            all_fields[field_name].append({
                'table': table_name,
                'field_info': field
            })

    # 分析关联关系
    for field_name, field_occurrences in all_fields.items():
        if len(field_occurrences) > 1:  # 字段在多个表中出现
            # 获取关联模式信息
            pattern_info = relationship_patterns.get(field_name, {
                'weight': 10,
                'type': '字段匹配',
                'description': f'{field_name}字段在多表中出现'
            })

            # 生成所有可能的关联组合
            for i in range(len(field_occurrences)):
                for j in range(i + 1, len(field_occurrences)):
                    from_table = field_occurrences[i]['table']
                    to_table = field_occurrences[j]['table']

                    # 判断关联方向（主表 -> 从表）
                    from_field_info = field_occurrences[i]['field_info']
                    to_field_info = field_occurrences[j]['field_info']

                    # 如果有主键，则主键表作为主表
                    if from_field_info.get('is_primary') and not to_field_info.get('is_primary'):
                        direction = 'one_to_many'
                        strength = 'strong'
                    elif to_field_info.get('is_primary') and not from_field_info.get('is_primary'):
                        # 交换方向
                        from_table, to_table = to_table, from_table
                        direction = 'one_to_many'
                        strength = 'strong'
                    else:
                        direction = 'many_to_many'
                        strength = 'weak' if pattern_info['weight'] < 50 else 'medium'

                    relationships.append({
                        'from_table': from_table,
                        'from_field': field_name,
                        'to_table': to_table,
                        'to_field': field_name,
                        'type': pattern_info['type'],
                        'description': pattern_info['description'],
                        'weight': pattern_info['weight'],
                        'direction': direction,
                        'strength': strength
                    })

    # 按权重排序
    relationships.sort(key=lambda x: x['weight'], reverse=True)

    return relationships

def main():
    sql_file_path = '/Users/qihe/apps/codes/e_e/YGT.sql'

    print("正在解析Oracle SQL文件...")
    tables = parse_oracle_sql(sql_file_path)

    print("正在识别表关系...")
    relationships = identify_relationships(tables)

    # 生成报告
    result = {
        'database': 'YGT医共体系统',
        'table_count': len(tables),
        'tables': tables,
        'relationships': relationships
    }

    # 保存为JSON文件
    output_file = '/Users/qihe/apps/codes/e_e/database_structure.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"数据库结构分析完成！")
    print(f"共发现 {len(tables)} 个表")
    print(f"识别出 {len(relationships)} 个可能的关联关系")
    print(f"结果已保存到：{output_file}")

    # 打印表概览
    print("\n表概览：")
    for table_name, table_info in tables.items():
        print(f"- {table_name}: {table_info['comment']} ({len(table_info['fields'])}个字段)")

if __name__ == "__main__":
    main()
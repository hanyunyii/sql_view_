#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库字段中英文映射生成器
"""

import json
import re
from typing import Dict, List, Any

class FieldMapper:
    def __init__(self):
        # 常用医疗业务术语映射
        self.business_terms = {
            # 基础信息
            'HZJGNWYID': 'patient_unique_id',
            'YLJGMC': 'medical_institution_name',
            'SFZH': 'id_card_number',
            'XM': 'patient_name',
            'XBDM': 'gender_code',
            'XBMC': 'gender_name',
            'CSRQ': 'birth_date',
            'NL': 'age',
            'LXDH': 'phone_number',

            # 科室医生
            'KSBM': 'dept_code',
            'KSMC': 'dept_name',
            'JZKSBM': 'visit_dept_code',
            'JZKSMC': 'visit_dept_name',
            'YSBM': 'doctor_code',
            'YSMC': 'doctor_name',
            'ZZYSBM': 'attending_doctor_code',
            'ZZYSMC': 'attending_doctor_name',
            'JZYSBM': 'treating_doctor_code',
            'JZYSMC': 'treating_doctor_name',

            # 流水号和编码
            'ZYLSH': 'inpatient_serial_no',
            'MZLSH': 'outpatient_serial_no',
            'JZLSH': 'visit_serial_no',
            'CFLSH': 'prescription_serial_no',
            'BLWDLSH': 'medical_record_serial_no',

            # 时间相关
            'JZRQ': 'visit_date',
            'RYRQ': 'admission_date',
            'CYRQ': 'discharge_date',
            'SXSJ': 'writing_time',
            'CJSJ': 'creation_time',
            'CREATE_TIME': 'create_time',
            'SEND_TIME': 'send_time',
            'SEND_DEL_TIME': 'send_delete_time',

            # 状态字段
            'STATUS': 'status',
            'SEND_STATUS': 'send_status',
            'YXBZ': 'valid_flag',
            'TXBZ': 'special_flag',
            'WDBZ': 'temperature_flag',

            # 费用相关
            'ZFY': 'total_fee',
            'ZFJE': 'total_amount',
            'JE': 'amount',
            'DJ': 'unit_price',
            'SL': 'quantity',

            # 检验检查
            'JYSQDH': 'lab_request_no',
            'JCBGBH': 'exam_report_no',
            'JYJG': 'lab_result',
            'JCZD': 'exam_diagnosis',

            # 处方相关
            'YPBM': 'drug_code',
            'YPMC': 'drug_name',
            'YPGG': 'drug_spec',
            'YPDW': 'drug_unit',
            'CFTS': 'prescription_days',

            # 诊断相关
            'ZDBM': 'diagnosis_code',
            'ZDMC': 'diagnosis_name',
            'ZDLX': 'diagnosis_type',

            # 其他常用
            'BZ': 'remark',
            'SEND_MSG': 'send_message',
            'ID': 'id',
            'FZR': 'director',
            'ZJLX': 'id_type',
            'ZJH': 'id_number'
        }

        # 缩写映射规则
        self.abbreviation_rules = {
            'DM': 'code',
            'MC': 'name',
            'BM': 'code',
            'SJ': 'time',
            'RQ': 'date',
            'BZ': 'flag',
            'TS': 'days',
            'JE': 'amount',
            'FY': 'fee',
            'GG': 'spec',
            'DW': 'unit',
            'LX': 'type',
            'ZD': 'diagnosis',
            'YP': 'drug',
            'CF': 'prescription',
            'JY': 'lab',
            'JC': 'exam',
            'YS': 'doctor',
            'KS': 'dept',
            'HZ': 'patient'
        }

    def generate_english_field_name(self, chinese_field: str) -> str:
        """生成英文字段名"""
        # 优先使用业务术语映射
        if chinese_field in self.business_terms:
            return self.business_terms[chinese_field]

        # 通用转换规则
        english_name = chinese_field.lower()

        # 处理常见缩写
        for cn_abbr, en_word in self.abbreviation_rules.items():
            if chinese_field.endswith(cn_abbr):
                prefix = chinese_field[:-len(cn_abbr)]
                if prefix:
                    english_name = f"{prefix.lower()}_{en_word}"
                else:
                    english_name = en_word
                break

        return english_name

    def create_table_mapping(self, database_data: Dict[str, Any]) -> Dict[str, Any]:
        """创建表和字段的完整映射"""
        mapping_data = {
            'database': database_data['database'],
            'mapping_info': {
                'created_by': 'YGT Database Field Mapper',
                'mapping_rules': 'Chinese to English field name mapping'
            },
            'table_mappings': {},
            'tables_english': {}
        }

        for table_name, table_info in database_data['tables'].items():
            # 生成英文表名
            english_table_name = self.generate_english_table_name(table_name)

            # 创建字段映射
            field_mappings = {}
            english_fields = []

            for field in table_info['fields']:
                chinese_name = field['name']
                english_name = self.generate_english_field_name(chinese_name)

                field_mappings[chinese_name] = english_name

                # 创建英文字段定义
                english_field = {
                    'name': english_name,
                    'chinese_name': chinese_name,
                    'type': field['type'],
                    'is_primary': field['is_primary'],
                    'is_not_null': field['is_not_null'],
                    'default_value': field['default_value'],
                    'comment': field['comment']
                }
                english_fields.append(english_field)

            # 存储映射信息
            mapping_data['table_mappings'][table_name] = {
                'english_name': english_table_name,
                'chinese_name': table_name,
                'field_mappings': field_mappings
            }

            # 存储英文表结构
            mapping_data['tables_english'][english_table_name] = {
                'name': english_table_name,
                'chinese_name': table_name,
                'comment': table_info['comment'],
                'fields': english_fields
            }

        return mapping_data

    def generate_english_table_name(self, chinese_table_name: str) -> str:
        """生成英文表名"""
        # 移除YGT_TB前缀，转换为英文
        table_mappings = {
            'YGT_KSXX': 'departments',
            'YGT_TBHZJBXX': 'patients',
            'YGT_TBMZGH': 'outpatient_registrations',
            'YGT_TBMZJZJL': 'outpatient_visits',
            'YGT_TBMZCFZXX': 'outpatient_prescriptions',
            'YGT_TBMZCFMX': 'outpatient_prescription_details',
            'YGT_TBMZSFHZ': 'outpatient_payments',
            'YGT_TBMZSFMX': 'outpatient_payment_details',
            'YGT_TBZYJZJL': 'inpatient_visits',
            'YGT_TBZYSFJS': 'inpatient_payments',
            'YGT_TBZYSFMX': 'inpatient_payment_details',
            'YGT_TBZYYZMX': 'inpatient_orders',
            'YGT_TBJYSQD': 'lab_requests',
            'YGT_TBJYJG': 'lab_results',
            'YGT_TBJCGB': 'exam_reports',
            'YGT_TBSSMX': 'surgery_details',
            'YGT_TBZDMX': 'diagnosis_details',
            'YGT_TBDZBLSYXX': 'medical_records',
            'YGT_TBYHRYJBXX': 'staff_info'
        }

        return table_mappings.get(chinese_table_name, chinese_table_name.lower())

def main():
    # 读取原始数据库结构
    with open('/Users/qihe/apps/codes/e_e/database_structure.json', 'r', encoding='utf-8') as f:
        database_data = json.load(f)

    # 创建映射器
    mapper = FieldMapper()

    # 生成映射数据
    mapping_data = mapper.create_table_mapping(database_data)

    # 保存映射数据
    with open('/Users/qihe/apps/codes/e_e/field_mapping.json', 'w', encoding='utf-8') as f:
        json.dump(mapping_data, f, ensure_ascii=False, indent=2)

    print("字段映射生成完成！")
    print(f"已生成 {len(mapping_data['table_mappings'])} 个表的中英文字段映射")
    print("映射文件已保存到：field_mapping.json")

    # 打印部分示例
    print("\n示例映射：")
    for i, (table_name, mapping) in enumerate(mapping_data['table_mappings'].items()):
        if i >= 3:  # 只显示前3个表
            break
        print(f"\n表: {table_name} -> {mapping['english_name']}")
        field_mappings = mapping['field_mappings']
        for j, (cn_field, en_field) in enumerate(field_mappings.items()):
            if j >= 5:  # 只显示前5个字段
                print("    ...")
                break
            print(f"  {cn_field} -> {en_field}")

if __name__ == "__main__":
    main()
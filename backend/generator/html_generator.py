"""HTML 报告生成器

使用 Jinja2 模板引擎生成数据库结构分析的 HTML 报告
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any
from jinja2 import Environment, FileSystemLoader, select_autoescape
from backend.core.logger import logger


class HTMLGenerator:
    """HTML 报告生成器"""

    def __init__(self, template_dir: str = None):
        """初始化 HTML 生成器

        Args:
            template_dir: 模板目录路径,默认为 backend/templates/
        """
        if template_dir is None:
            # 获取当前文件所在目录的父目录
            current_dir = Path(__file__).parent.parent
            template_dir = str(current_dir / "templates")

        self.template_dir = template_dir
        self.env = Environment(
            loader=FileSystemLoader(template_dir),
            autoescape=select_autoescape(['html', 'xml'])
        )

        logger.info(f"HTML生成器初始化完成,模板目录: {template_dir}")

    def generate_from_json(
        self,
        json_file_path: str,
        output_file_path: str,
        template_name: str = "database_report.html"
    ) -> str:
        """从 JSON 分析结果生成 HTML 报告

        Args:
            json_file_path: JSON 分析结果文件路径
            output_file_path: 输出的 HTML 文件路径
            template_name: 使用的模板名称

        Returns:
            生成的 HTML 文件路径

        Raises:
            FileNotFoundError: JSON 文件不存在
            ValueError: JSON 格式错误
        """
        try:
            # 读取 JSON 文件
            logger.info(f"读取 JSON 文件: {json_file_path}")
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # 生成 HTML
            html_content = self.generate_from_data(data, template_name)

            # 写入文件
            output_path = Path(output_file_path)
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(html_content)

            logger.info(f"HTML 报告生成成功: {output_file_path}")
            return str(output_path)

        except FileNotFoundError:
            logger.error(f"JSON 文件不存在: {json_file_path}")
            raise
        except json.JSONDecodeError as e:
            logger.error(f"JSON 格式错误: {str(e)}")
            raise ValueError(f"JSON 格式错误: {str(e)}")
        except Exception as e:
            logger.error(f"生成 HTML 报告失败: {str(e)}")
            raise

    def generate_from_data(
        self,
        data: Dict[str, Any],
        template_name: str = "database_report.html"
    ) -> str:
        """从数据字典生成 HTML 内容

        Args:
            data: 包含数据库分析结果的字典
            template_name: 使用的模板名称

        Returns:
            生成的 HTML 内容字符串
        """
        try:
            # 加载模板
            template = self.env.get_template(template_name)

            # 准备模板数据
            template_data = self._prepare_template_data(data)

            # 渲染模板
            html_content = template.render(**template_data)

            logger.debug("HTML 内容渲染成功")
            return html_content

        except Exception as e:
            logger.error(f"渲染 HTML 模板失败: {str(e)}")
            raise

    def _prepare_template_data(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """准备模板渲染所需的数据

        Args:
            data: 原始分析数据

        Returns:
            处理后的模板数据
        """
        # 提取基本信息
        database_name = data.get('database_name', '未命名数据库')
        tables = data.get('tables', [])
        relationships = data.get('relationships', [])

        # 计算统计信息
        table_count = len(tables)
        field_count = sum(len(table.get('fields', [])) for table in tables)
        relationship_count = len(relationships)

        # 生成时间
        generate_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # 为关系添加字段注释信息
        enriched_relationships = []
        table_field_map = {}

        # 构建表字段映射
        for table in tables:
            table_name = table.get('name')
            table_field_map[table_name] = {}
            for field in table.get('fields', []):
                field_name = field.get('name')
                table_field_map[table_name][field_name] = field.get('comment', '')

        # 丰富关系数据
        for rel in relationships:
            enriched_rel = rel.copy()
            from_table = rel.get('from_table')
            from_field = rel.get('from_field')
            to_table = rel.get('to_table')
            to_field = rel.get('to_field')

            # 添加字段注释
            if from_table in table_field_map and from_field in table_field_map[from_table]:
                enriched_rel['from_field_comment'] = table_field_map[from_table][from_field]

            if to_table in table_field_map and to_field in table_field_map[to_table]:
                enriched_rel['to_field_comment'] = table_field_map[to_table][to_field]

            enriched_relationships.append(enriched_rel)

        # 返回模板数据
        return {
            'database_name': database_name,
            'generate_time': generate_time,
            'table_count': table_count,
            'field_count': field_count,
            'relationship_count': relationship_count,
            'tables': tables,
            'relationships': enriched_relationships,
        }


# 便捷函数
def generate_html_report(
    json_file_path: str,
    output_file_path: str,
    template_name: str = "database_report.html"
) -> str:
    """生成 HTML 报告的便捷函数

    Args:
        json_file_path: JSON 分析结果文件路径
        output_file_path: 输出的 HTML 文件路径
        template_name: 使用的模板名称

    Returns:
        生成的 HTML 文件路径
    """
    generator = HTMLGenerator()
    return generator.generate_from_json(json_file_path, output_file_path, template_name)
"""
两阶段SQL生成器
阶段1: 语义选表 - 根据用户问题选择最相关的候选表
阶段2: 生成SQL - 根据候选表DDL生成MySQL查询语句
"""
import json
import re
from typing import List, Dict, Any, Optional
from llm_client import LLMClient


class SQLGenerator:
    def __init__(self, llm_client: LLMClient, table_index_path: str = "table_index.json"):
        self.llm_client = llm_client
        self.table_index_path = table_index_path
        self.table_index = self._load_table_index()
        self.schema = None

    def _load_table_index(self) -> Dict[str, Any]:
        """加载表索引"""
        with open(self.table_index_path, "r", encoding="utf-8") as f:
            return json.load(f)

    def load_schema(self, schema: Dict[str, Any]):
        """加载数据库实际DDL"""
        self.schema = schema

    async def select_tables(self, question: str, top_k: int = 10) -> List[Dict[str, Any]]:
        """
        阶段1: 语义选表
        根据用户问题，从table_index中选择最相关的候选表
        """
        tables_info = self.table_index.get("tables", [])

        # 构建表描述信息
        table_descriptions = []
        for table in tables_info:
            fields_desc = ", ".join([
                f"{f['name']}({f.get('description', '')})"
                for f in table.get("fields", [])
            ])
            table_descriptions.append(
                f"表名: {table['name']}, 描述: {table['description']}, 字段: {fields_desc}"
            )

        tables_text = "\n".join(table_descriptions)

        prompt = f"""你是一个数据库专家。根据用户的问题，从以下表中选择最相关的候选表。

用户问题: {question}

可用表:
{tables_text}

请选择最相关的表（最多{top_k}个），只返回表名，用逗号分隔。
例如: orders, users, products"""

        result = await self.llm_client.generate(prompt)

        # 解析返回的表名
        selected_names = [name.strip() for name in result.split(",")]

        # 过滤出实际存在的表
        table_map = {t["name"]: t for t in tables_info}
        selected_tables = []
        for name in selected_names:
            if name in table_map:
                selected_tables.append(table_map[name])

        return selected_tables[:top_k]

    async def generate_sql(
        self,
        question: str,
        selected_tables: List[Dict[str, Any]]
    ) -> str:
        """
        阶段2: 生成SQL
        根据用户问题和候选表结构，生成MySQL查询语句
        """
        # 构建表结构描述
        if self.schema:
            # 使用数据库实际DDL
            ddl_parts = []
            for table in selected_tables:
                table_name = table["name"]
                if table_name in self.schema.get("tables", {}):
                    columns = self.schema["tables"][table_name]["columns"]
                    col_str = ", ".join([
                        f"{c['name']} {c['type']}"
                        for c in columns
                    ])
                    ddl_parts.append(f"表 {table_name}: {col_str}")
            ddl_text = "\n".join(ddl_parts)
        else:
            # 使用table_index中的描述
            ddl_parts = []
            for table in selected_tables:
                table_name = table["name"]
                table_desc = table.get("description", "")
                fields = table.get("fields", [])
                col_str = ", ".join([
                    f"{f['name']} {f.get('type', '')} ({f.get('description', '')})"
                    for f in fields
                ])
                ddl_parts.append(f"表 {table_name} ({table_desc}): {col_str}")
            ddl_text = "\n".join(ddl_parts)

        prompt = f"""你是MySQL专家。根据以下表结构和用户问题，生成SQL查询语句。

表结构:
{ddl_text}

用户问题: {question}

要求:
1. 只返回SQL语句，不要其他内容
2. 使用标准的MySQL语法
3. 确保SQL语法正确
4. 只查询需要的字段，避免 SELECT *
5. 如需JOIN，确保关联条件正确

请生成SQL:"""

        sql = await self.llm_client.generate(prompt)

        # 清理SQL，移除可能的markdown代码块标记
        sql = re.sub(r'^```sql\n', '', sql, flags=re.MULTILINE)
        sql = re.sub(r'^```\n', '', sql, flags=re.MULTILINE)
        sql = re.sub(r'\n```$', '', sql)
        sql = sql.strip()

        return sql

    async def generate(self, question: str) -> str:
        """
        完整的两阶段SQL生成流程
        1. 语义选表
        2. 生成SQL
        """
        # 阶段1: 选择候选表
        selected_tables = await self.select_tables(question)

        if not selected_tables:
            raise ValueError("无法找到相关的表")

        # 阶段2: 生成SQL
        sql = await self.generate_sql(question, selected_tables)

        return sql
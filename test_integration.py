"""
集成测试：完整流程测试
自然语言 → SQL生成 → 纠错执行 → Excel导出

使用 SQLite 测试数据库
"""
import asyncio
import json
import sys
import io
import sqlite3
import re
from pathlib import Path

# 修复Windows控制台编码问题
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from llm_client import DeepSeekClient
from sql_generator import SQLGenerator
from exporter import ExcelExporter


# 简化的执行器（不依赖pymysql）
class SimpleExecutor:
    def __init__(self, db_client, llm_client, max_retries=3):
        self.db_client = db_client
        self.llm_client = llm_client
        self.max_retries = max_retries
        self.execution_history = []

    def _classify_error(self, error_message: str):
        error_lower = error_message.lower()
        if "syntax" in error_lower:
            return "syntax"
        if "no such column" in error_lower or "unknown column" in error_lower:
            return "field_not_found"
        if "no such table" in error_lower:
            return "table_not_found"
        return "other"

    async def _fix_sql(self, sql: str, error_message: str, error_type: str, db_schema):
        schema_info = []
        for table_name, table_data in db_schema.get("tables", {}).items():
            cols = ", ".join([c["name"] for c in table_data.get("columns", [])])
            schema_info.append(f"{table_name}: {cols}")
        schema_text = "\n".join(schema_info)

        prompt = f"""你是一个SQL专家。下面有一条SQL语句执行失败，请修正。

原始SQL:
{sql}

错误信息: {error_message}
错误类型: {error_type}

数据库表结构:
{schema_text}

只返回修正后的SQL语句。"""

        fixed_sql = await self.llm_client.generate(prompt)
        fixed_sql = re.sub(r'^```sql\n', '', fixed_sql, flags=re.MULTILINE)
        fixed_sql = re.sub(r'^```\n', '', fixed_sql, flags=re.MULTILINE)
        fixed_sql = re.sub(r'\n```$', '', fixed_sql)
        return fixed_sql.strip()

    async def execute_with_retry(self, sql: str, db_schema=None):
        current_sql = sql
        last_error = None

        for attempt in range(self.max_retries):
            try:
                results = self.db_client.execute_query(current_sql)
                self.execution_history.append({
                    "attempt": attempt + 1,
                    "sql": current_sql,
                    "status": "success",
                    "result_count": len(results)
                })
                return results, self.execution_history
            except Exception as e:
                last_error = e
                error_type = self._classify_error(str(e))
                self.execution_history.append({
                    "attempt": attempt + 1,
                    "sql": current_sql,
                    "status": "failed",
                    "error_type": error_type,
                    "error_message": str(e)
                })

                if attempt < self.max_retries - 1:
                    print(f"      第{attempt+1}次失败: {error_type}")
                    current_sql = await self._fix_sql(current_sql, str(e), error_type, db_schema)

        raise Exception(f"执行失败，已重试{self.max_retries}次: {last_error}")


# 简单的SQLite客户端（兼容接口）
class SQLiteClient:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.connection = None

    def connect(self):
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row

    def disconnect(self):
        if self.connection:
            self.connection.close()
            self.connection = None

    def execute_query(self, sql: str, params=None):
        if not self.connection:
            self.connect()

        cursor = self.connection.cursor()
        cursor.execute(sql, params or ())

        # 判断是否为SELECT语句
        sql_upper = sql.strip().upper()
        if sql_upper.startswith("SELECT"):
            rows = cursor.fetchall()
            # 转换为字典列表
            return [dict(row) for row in rows]
        else:
            self.connection.commit()
            return []

    def get_schema(self):
        """获取数据库表结构"""
        if not self.connection:
            self.connect()

        cursor = self.connection.cursor()
        schema = {"tables": {}}

        # 获取所有表
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()

        for table in tables:
            table_name = table[0]

            # 获取表结构
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()

            schema["tables"][table_name] = {
                "columns": [
                    {
                        "name": col[1],
                        "type": col[2],
                        "nullable": not col[3],
                        "key": "PRI" if col[5] else ""
                    }
                    for col in columns
                ]
            }

        return schema

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()


def create_llm_client(api_key: str):
    """创建LLM客户端"""
    return DeepSeekClient(api_key, "deepseek-chat", 60)


async def test_scenario(query: str, db_client, llm_client, sql_generator, executor, exporter, schema):
    """测试单个场景"""
    print(f"\n{'='*60}")
    print(f"测试场景: {query}")
    print(f"{'='*60}")

    try:
        # 1. 生成SQL
        print("\n[1/3] 生成SQL...")
        selected_tables = await sql_generator.select_tables(query)
        print(f"      选择的表: {[t['name'] for t in selected_tables]}")

        sql = await sql_generator.generate_sql(query, selected_tables)
        print(f"      SQL: {sql}")

        # 2. 执行SQL
        print("\n[2/3] 执行SQL...")
        results, history = await executor.execute_with_retry(sql, schema)

        for h in history:
            if h["status"] == "success":
                print(f"      执行成功 (第{h['attempt']}次)")
            else:
                print(f"      第{h['attempt']}次失败: {h.get('error_type', 'unknown')}")

        print(f"      查询到 {len(results)} 条记录")

        # 3. 导出Excel
        print("\n[3/3] 导出Excel...")
        if results:
            # 显示前3条数据
            print(f"      数据预览:")
            for i, row in enumerate(results[:3], 1):
                print(f"        {i}. {row}")

            filepath = exporter.export(results, query=query)
            print(f"      导出成功: {filepath}")
        else:
            print("      没有数据")

        return True, results

    except Exception as e:
        print(f"\n      错误: {e}")
        import traceback
        traceback.print_exc()
        return False, []


async def main():
    # 获取API key
    api_key = sys.argv[1] if len(sys.argv) > 1 else None
    if not api_key:
        print("用法: python test_integration.py <API_KEY>")
        print("示例: python test_integration.py sk-xxx")
        sys.exit(1)

    # 测试数据库路径
    db_path = Path(__file__).parent / "tests" / "test.db"

    if not db_path.exists():
        print(f"错误: 测试数据库不存在 {db_path}")
        sys.exit(1)

    # 初始化组件
    print("初始化组件...")
    llm_client = create_llm_client(api_key)
    db_client = SQLiteClient(str(db_path))
    sql_generator = SQLGenerator(llm_client)
    executor = SimpleExecutor(db_client, llm_client, max_retries=3)
    exporter = ExcelExporter(output_dir="./exports")

    # 连接数据库并获取schema
    print(f"连接数据库: {db_path}")
    db_client.connect()
    schema = db_client.get_schema()
    print(f"发现 {len(schema['tables'])} 张表")
    print(f"表: {list(schema['tables'].keys())}")

    sql_generator.load_schema(schema)

    # 测试场景
    test_cases = [
        "查询所有用户的信息",
        "查询每个订单的用户姓名和电话号码",
        "统计每个商品分类下的商品数量",
        "查询订单金额最高的10个订单",
    ]

    results = {}
    for query in test_cases:
        success, data = await test_scenario(
            query, db_client, llm_client,
            sql_generator, executor, exporter, schema
        )
        results[query] = {"success": success, "count": len(data)}

    # 汇总
    print(f"\n{'='*60}")
    print("测试结果汇总")
    print(f"{'='*60}")
    for query, result in results.items():
        status = "✅" if result["success"] else "❌"
        print(f"{status} {query}: {result['count']} 条")

    passed = sum(1 for r in results.values() if r["success"])
    print(f"\n总计: {passed}/{len(results)} 通过")

    db_client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())
"""
M4: 纠错执行引擎
功能：执行SQL → 报错 → LLM修正 → 重试
"""
import re
import json
from typing import List, Dict, Any, Optional, Tuple
from llm_client import LLMClient
from db_query import DatabaseClient


class ExecutionError(Exception):
    """执行错误异常"""
    def __init__(self, message: str, error_type: str, original_sql: str):
        super().__init__(message)
        self.message = message
        self.error_type = error_type  # syntax, field_not_found, table_not_found, permission, other
        self.original_sql = original_sql


class Executor:
    def __init__(
        self,
        db_client: DatabaseClient,
        llm_client: LLMClient,
        max_retries: int = 3
    ):
        self.db_client = db_client
        self.llm_client = llm_client
        self.max_retries = max_retries
        self.execution_history: List[Dict[str, Any]] = []

    def _classify_error(self, error_message: str) -> Tuple[str, str]:
        """
        分类错误类型
        返回: (error_type, description)
        """
        error_lower = error_message.lower()

        # 语法错误
        if any(kw in error_lower for kw in ["syntax", "near", "you have an error in your sql"]):
            return "syntax", "SQL语法错误"

        # 字段不存在
        if "unknown column" in error_lower or "field" in error_lower:
            return "field_not_found", "字段不存在"

        # 表不存在
        if "table" in error_lower and "doesn't exist" in error_lower:
            return "table_not_found", "表不存在"

        # 权限错误
        if "denied" in error_lower or "permission" in error_lower:
            return "permission", "权限不足"

        # 其他错误
        return "other", error_message

    async def _fix_sql(
        self,
        sql: str,
        error_message: str,
        error_type: str,
        db_schema: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        调用LLM修正SQL
        """
        # 构建上下文
        if db_schema:
            schema_info = []
            for table_name, table_data in db_schema.get("tables", {}).items():
                cols = ", ".join([c["name"] for c in table_data.get("columns", [])])
                schema_info.append(f"{table_name}: {cols}")
            schema_text = "\n".join(schema_info)
        else:
            schema_text = "（无可用表结构信息）"

        prompt = f"""你是一个SQL专家。下面有一条SQL语句执行失败，请分析错误原因并修正。

原始SQL:
{sql}

错误信息: {error_message}
错误类型: {error_type}

数据库表结构:
{schema_text}

要求:
1. 分析错误原因
2. 只返回修正后的SQL语句，不要其他内容
3. 确保SQL语法正确

修正后的SQL:"""

        fixed_sql = await self.llm_client.generate(prompt)

        # 清理SQL
        fixed_sql = re.sub(r'^```sql\n', '', fixed_sql, flags=re.MULTILINE)
        fixed_sql = re.sub(r'^```\n', '', fixed_sql, flags=re.MULTILINE)
        fixed_sql = re.sub(r'\n```$', '', fixed_sql)
        fixed_sql = fixed_sql.strip()

        return fixed_sql

    def execute(self, sql: str) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        执行SQL（同步版本）
        返回: (results, error_message)
        """
        try:
            results = self.db_client.execute_query(sql)
            return results, None
        except Exception as e:
            error_msg = str(e)
            error_type, _ = self._classify_error(error_msg)
            raise ExecutionError(error_msg, error_type, sql)

    async def execute_with_retry(
        self,
        sql: str,
        db_schema: Optional[Dict[str, Any]] = None
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """
        带重试的执行
        返回: (results, execution_history)
        """
        current_sql = sql
        last_error = None

        for attempt in range(self.max_retries):
            try:
                # 尝试执行
                results, error = self._execute_single(current_sql)

                if error is None:
                    # 执行成功
                    self.execution_history.append({
                        "attempt": attempt + 1,
                        "sql": current_sql,
                        "status": "success",
                        "result_count": len(results)
                    })
                    return results, self.execution_history

            except ExecutionError as e:
                last_error = e
                error_type = e.error_type
                error_message = e.message

                self.execution_history.append({
                    "attempt": attempt + 1,
                    "sql": current_sql,
                    "status": "failed",
                    "error_type": error_type,
                    "error_message": error_message
                })

                # 如果还有重试次数，尝试修正SQL
                if attempt < self.max_retries - 1:
                    print(f"  第 {attempt + 1} 次执行失败: {error_type}")
                    print(f"    错误: {error_message[:100]}...")
                    print(f"    正在修正SQL...")

                    current_sql = await self._fix_sql(
                        current_sql,
                        error_message,
                        error_type,
                        db_schema
                    )

                    print(f"    修正后SQL: {current_sql[:100]}...")

        # 达到最大重试次数
        raise ExecutionError(
            f"执行失败，已重试 {self.max_retries} 次: {last_error.message}",
            last_error.error_type,
            sql
        )

    def _execute_single(self, sql: str) -> Tuple[List[Dict[str, Any]], Optional[str]]:
        """
        单次执行SQL
        """
        try:
            results = self.db_client.execute_query(sql)
            return results, None
        except Exception as e:
            return [], str(e)

    def get_history(self) -> List[Dict[str, Any]]:
        """获取执行历史"""
        return self.execution_history

    def clear_history(self):
        """清空执行历史"""
        self.execution_history = []


async def execute_query(
    sql: str,
    db_config: Dict[str, Any],
    llm_client: LLMClient,
    max_retries: int = 3,
    db_schema: Optional[Dict[str, Any]] = None
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """
    便捷函数：执行SQL并自动重试
    """
    db_client = DatabaseClient(
        host=db_config["host"],
        port=db_config["port"],
        user=db_config["user"],
        password=db_config["password"],
        database=db_config["database"]
    )

    executor = Executor(db_client, llm_client, max_retries)

    try:
        db_client.connect()
        results, history = await executor.execute_with_retry(sql, db_schema)
        return results, history
    finally:
        db_client.disconnect()
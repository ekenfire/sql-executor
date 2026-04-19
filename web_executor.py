"""
Web执行器 - 简化版，不依赖pymysql
"""
import re
from typing import Dict, Any, Optional, Tuple, List


class ExecutionError(Exception):
    def __init__(self, message: str, error_type: str, original_sql: str):
        super().__init__(message)
        self.message = message
        self.error_type = error_type
        self.original_sql = original_sql


class WebExecutor:
    def __init__(self, db_client, llm_client, max_retries: int = 3):
        self.db_client = db_client
        self.llm_client = llm_client
        self.max_retries = max_retries
        self.execution_history: List[Dict[str, Any]] = []

    def _classify_error(self, error_message: str) -> Tuple[str, str]:
        error_lower = error_message.lower()
        if "syntax" in error_lower or "near" in error_lower:
            return "syntax", "SQL语法错误"
        if "no such column" in error_lower or "unknown column" in error_lower:
            return "field_not_found", "字段不存在"
        if "no such table" in error_lower:
            return "table_not_found", "表不存在"
        if "denied" in error_lower:
            return "permission", "权限不足"
        return "other", error_message

    async def _fix_sql(self, sql: str, error_message: str, error_type: str, db_schema: Optional[Dict[str, Any]] = None) -> str:
        if db_schema:
            schema_info = []
            for table_name, table_data in db_schema.get("tables", {}).items():
                cols = ", ".join([c["name"] for c in table_data.get("columns", [])])
                schema_info.append(f"{table_name}: {cols}")
            schema_text = "\n".join(schema_info)
        else:
            schema_text = "（无可用表结构信息）"

        prompt = f"""你是一个SQL专家。下面有一条SQL语句执行失败，请修正。

原始SQL:
{sql}

错误信息: {error_message}
错误类型: {error_type}

数据库表结构:
{schema_text}

要求：只返回修正后的SQL语句，不要其他内容。"""

        fixed_sql = await self.llm_client.generate(prompt)
        fixed_sql = re.sub(r'^```sql\n', '', fixed_sql, flags=re.MULTILINE)
        fixed_sql = re.sub(r'^```\n', '', fixed_sql, flags=re.MULTILINE)
        fixed_sql = re.sub(r'\n```$', '', fixed_sql)
        return fixed_sql.strip()

    async def execute_with_retry(self, sql: str, db_schema: Optional[Dict[str, Any]] = None) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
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
                error_type, error_desc = self._classify_error(str(e))
                self.execution_history.append({
                    "attempt": attempt + 1,
                    "sql": current_sql,
                    "status": "failed",
                    "error_type": error_type,
                    "error_message": str(e)
                })

                if attempt < self.max_retries - 1:
                    current_sql = await self._fix_sql(current_sql, str(e), error_type, db_schema)

        raise ExecutionError(f"执行失败，已重试{self.max_retries}次: {last_error}", "max_retries", sql)

    def get_history(self) -> List[Dict[str, Any]]:
        return self.execution_history

    def clear_history(self):
        self.execution_history = []
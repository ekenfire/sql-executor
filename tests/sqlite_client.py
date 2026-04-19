import sqlite3
from typing import List, Dict, Any, Optional


class SQLiteClient:
    def __init__(self, db_path: str, max_rows: int = 10000):
        self.db_path = db_path
        self.max_rows = max_rows
        self.connection = None

    def connect(self):
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row

    def disconnect(self):
        if self.connection:
            self.connection.close()
            self.connection = None

    def execute_query(self, sql: str, params: Optional = None) -> List[Dict[str, Any]]:
        if not self.connection:
            self.connect()

        try:
            cursor = self.connection.cursor()
            cursor.execute(sql, params or ())

            results = cursor.fetchmany(self.max_rows)
            return [dict(row) for row in results]
        except Exception as e:
            raise Exception(f"查询执行失败: {str(e)}")

    def get_schema(self) -> Dict[str, Any]:
        if not self.connection:
            self.connect()

        schema = {"tables": {}}

        cursor = self.connection.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()

        for table in tables:
            table_name = table[0]

            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()

            schema["tables"][table_name] = {
                "columns": [
                    {
                        "name": col[1],
                        "type": col[2],
                        "nullable": not col[3],
                        "key": "PRI" if col[5] == 1 else ""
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

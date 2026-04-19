import pymysql
from typing import List, Dict, Any, Optional


class DatabaseClient:
    def __init__(self, host: str, port: int, user: str, password: str, database: str, max_rows: int = 10000):
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.max_rows = max_rows
        self.connection = None

    def connect(self):
        self.connection = pymysql.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
            cursorclass=pymysql.cursors.DictCursor,
            connect_timeout=30,
            read_timeout=30
        )

    def disconnect(self):
        if self.connection:
            self.connection.close()
            self.connection = None

    def execute_query(self, sql: str, params: Optional[tuple] = None) -> List[Dict[str, Any]]:
        if not self.connection:
            self.connect()

        try:
            with self.connection.cursor() as cursor:
                cursor.execute(sql, params or ())

                columns = [desc[0] for desc in cursor.description]
                results = cursor.fetchmany(self.max_rows)

                return results
        except Exception as e:
            raise Exception(f"查询执行失败: {str(e)}")

    def get_schema(self) -> Dict[str, Any]:
        if not self.connection:
            self.connect()

        schema = {"tables": {}}

        with self.connection.cursor() as cursor:
            cursor.execute("SHOW TABLES")
            tables = cursor.fetchall()

            for table in tables:
                table_name = list(table.values())[0]

                cursor.execute(f"DESCRIBE {table_name}")
                columns = cursor.fetchall()

                schema["tables"][table_name] = {
                    "columns": [
                        {
                            "name": col["Field"],
                            "type": col["Type"],
                            "nullable": col["Null"] == "YES",
                            "key": col["Key"]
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

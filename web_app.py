"""
Web查询界面后端
Flask API: 自然语言查询 → SQL生成 → 执行 → 返回Excel
"""
import os
import json
import asyncio
from pathlib import Path
from flask import Flask, request, jsonify, send_file, send_from_directory
from flask_cors import CORS

from llm_client import DeepSeekClient
from db_query import DatabaseClient
from sql_generator import SQLGenerator
from web_executor import WebExecutor
from exporter import ExcelExporter

app = Flask(__name__)
CORS(app)

# 配置
CONFIG_PATH = Path("config.json")
EXPORTS_DIR = Path("./exports")

# 全局组件
llm_client = None
db_client = None
sql_generator = None
executor = None
exporter = None
config = None


def load_config():
    global config, llm_client, db_client, sql_generator, executor, exporter

    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        config = json.load(f)

    # 创建LLM客户端
    api_key = config.get("llm", {}).get("api_key", "")
    if api_key and len(api_key) > 20:
        llm_client = DeepSeekClient(api_key, "deepseek-chat", 60)
    else:
        api_key = os.environ.get("QWEN_API_KEY") or api_key
        llm_client = DeepSeekClient(api_key, "deepseek-chat", 60)

    # 创建数据库客户端
    db_config = config.get("database", {})
    db_type = db_config.get("type", "sqlite")

    if db_type == "sqlite":
        db_path = db_config.get("path", "tests/test.db")
        db_client = SQLiteClient(db_path)
    else:
        db_client = DatabaseClient(
            host=db_config.get("host", "localhost"),
            port=db_config.get("port", 3306),
            user=db_config.get("user", "root"),
            password=db_config.get("password", ""),
            database=db_config.get("database", "")
        )

    # 其他组件
    sql_generator = SQLGenerator(llm_client)
    executor = WebExecutor(db_client, llm_client, max_retries=config.get("executor", {}).get("max_retries", 3))
    exporter = ExcelExporter(
        output_dir=EXPORTS_DIR,
        filename_template=config.get("output", {}).get("filename_template", "{date}_{query}.xlsx")
    )


# 简化的SQLite客户端
class SQLiteClient:
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.connection = None

    def connect(self):
        import sqlite3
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

        if sql.strip().upper().startswith("SELECT"):
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        else:
            self.connection.commit()
            return []

    def get_schema(self):
        if not self.connection:
            self.connect()

        import sqlite3
        cursor = self.connection.cursor()
        schema = {"tables": {}}

        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = cursor.fetchall()

        for table in tables:
            table_name = table[0]
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns = cursor.fetchall()

            schema["tables"][table_name] = {
                "columns": [
                    {"name": col[1], "type": col[2], "nullable": not col[3], "key": "PRI" if col[5] else ""}
                    for col in columns
                ]
            }

        return schema


# 同步包装器
def run_async(coro):
    return asyncio.run(coro)


# API路由
@app.route("/api/query", methods=["POST"])
def query():
    """执行查询"""
    data = request.get_json()
    query_text = data.get("query", "")

    if not query_text:
        return jsonify({"error": "查询内容不能为空"}), 400

    try:
        # 连接数据库
        db_client.connect()

        try:
            # 1. 获取Schema
            schema = db_client.get_schema()
            sql_generator.load_schema(schema)

            # 2. 生成SQL (async -> sync)
            sql = run_async(sql_generator.generate(query_text))

            # 3. 执行SQL（带重试）(async -> sync)
            results, history = run_async(executor.execute_with_retry(sql, schema))

            # 4. 导出Excel
            if results:
                filepath = exporter.export(results, query=query_text)
                filename = Path(filepath).name
                download_url = f"/api/download/{filename}"

                return jsonify({
                    "success": True,
                    "sql": sql,
                    "data": results[:100],
                    "total": len(results),
                    "download_url": download_url,
                    "history": history
                })
            else:
                return jsonify({
                    "success": True,
                    "sql": sql,
                    "data": [],
                    "total": 0,
                    "message": "没有查询到数据"
                })

        finally:
            db_client.disconnect()

    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@app.route("/api/download/<filename>", methods=["GET"])
def download_file(filename):
    """下载Excel文件"""
    filepath = EXPORTS_DIR / filename
    if filepath.exists():
        return send_file(filepath, as_attachment=True)
    return jsonify({"error": "文件不存在"}), 404


@app.route("/api/tables", methods=["GET"])
def get_tables():
    """获取数据库表列表"""
    try:
        db_client.connect()
        try:
            schema = db_client.get_schema()
            tables = []
            for name, data in schema["tables"].items():
                tables.append({
                    "name": name,
                    "columns": [{"name": c["name"], "type": c["type"]} for c in data["columns"]]
                })
            return jsonify({"success": True, "tables": tables})
        finally:
            db_client.disconnect()
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/config", methods=["GET"])
def get_config():
    """获取配置信息（隐藏敏感信息）"""
    if config:
        safe_config = {
            "database": {
                "type": config.get("database", {}).get("type", "sqlite"),
                "path": config.get("database", {}).get("path", ""),
                "host": config.get("database", {}).get("host", ""),
                "port": config.get("database", {}).get("port", ""),
                "database": config.get("database", {}).get("database", "")
            },
            "llm": {
                "provider": config.get("llm", {}).get("provider", ""),
                "model": config.get("llm", {}).get("model", "")
            }
        }
        return jsonify(safe_config)
    return jsonify({"error": "配置未加载"}), 500


# 初始化
load_config()


@app.route("/")
def index():
    return send_from_directory("templates", "index.html")


if __name__ == "__main__":
    EXPORTS_DIR.mkdir(exist_ok=True)

    print("=" * 60)
    print("启动Web查询界面...")
    print("访问: http://localhost:5000")
    print("=" * 60)

    app.run(debug=True, host="0.0.0.0", port=5000)
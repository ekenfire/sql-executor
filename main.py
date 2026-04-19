"""
主程序：自然语言 → SQL生成 → 纠错执行 → Excel导出
"""
import asyncio
import json
import sys
import io
from pathlib import Path

from llm_client import QwenClient, DeepSeekClient
from db_query import DatabaseClient
from sql_generator import SQLGenerator
from executor import Executor
from exporter import ExcelExporter

# 修复Windows控制台编码问题
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def load_config():
    config_path = Path("config.json")
    if not config_path.exists():
        raise FileNotFoundError("config.json 不存在")

    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def create_llm_client(config, api_key=None):
    """根据配置或API key创建LLM客户端"""
    key = api_key or config.get("llm", {}).get("api_key", "")
    provider = config.get("llm", {}).get("provider", "qwen")

    # 自动检测key类型
    if key and len(key) > 20:
        return DeepSeekClient(key, "deepseek-chat", config.get("llm", {}).get("timeout", 60))
    elif provider == "deepseek":
        return DeepSeekClient(key, config.get("llm", {}).get("model", "deepseek-chat"), config.get("llm", {}).get("timeout", 60))
    else:
        return QwenClient(key, config.get("llm", {}).get("model", "qwen-plus"), config.get("llm", {}).get("timeout", 60))


async def main():
    # 解析参数
    api_key = None
    query = None

    for i, arg in enumerate(sys.argv[1:], 1):
        if not arg.startswith("-"):
            query = arg
        elif arg == "-k" and i < len(sys.argv):
            api_key = sys.argv[i]

    if not query:
        print("用法: python main.py \"查询需求\" [-k API_KEY]")
        print("示例: python main.py \"查询所有用户\"")
        sys.exit(1)

    try:
        config = load_config()

        llm_client = create_llm_client(config, api_key)

        db_client = DatabaseClient(
            host=config["database"]["host"],
            port=config["database"]["port"],
            user=config["database"]["user"],
            password=config["database"]["password"],
            database=config["database"]["database"]
        )

        max_retries = config.get("executor", {}).get("max_retries", 3)
        output_config = config.get("output", {})
        exporter = ExcelExporter(
            output_dir=output_config.get("path", "./exports"),
            filename_template=output_config.get("filename_template", "{date}_{query}.xlsx")
        )

        sql_generator = SQLGenerator(llm_client)

        print(f"\n{'='*60}")
        print(f"查询需求: {query}")
        print(f"{'='*60}\n")

        # 连接数据库
        db_client.connect()

        try:
            # 1. 获取数据库Schema
            print("[1/4] 正在获取数据库 Schema...")
            schema = db_client.get_schema()
            print(f"      发现 {len(schema['tables'])} 张表")
            sql_generator.load_schema(schema)

            # 2. 生成SQL
            print("\n[2/4] 正在生成 SQL...")
            sql = await sql_generator.generate(query)
            print(f"      生成的 SQL: {sql}")

            # 3. 执行SQL（带纠错重试）
            print("\n[3/4] 正在执行查询...")
            executor = Executor(db_client, llm_client, max_retries)
            results, history = await executor.execute_with_retry(sql, schema)

            # 显示执行历史
            for h in history:
                if h["status"] == "success":
                    print(f"      执行成功 (第{h['attempt']}次)")
                else:
                    print(f"      第{h['attempt']}次失败: {h.get('error_type', 'unknown')}")

            print(f"      查询到 {len(results)} 条记录")

            # 4. 导出Excel
            if results:
                print("\n[4/4] 正在导出 Excel...")
                filepath = exporter.export(results, query=query)
                print(f"      导出完成: {filepath}")
            else:
                print("\n[4/4] 没有查询到数据")

            print(f"\n{'='*60}")
            print("完成！")
            print(f"{'='*60}\n")

        finally:
            db_client.disconnect()

    except FileNotFoundError as e:
        print(f"错误: {e}")
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"配置文件格式错误: {e}")
        sys.exit(1)
    except KeyError as e:
        print(f"配置文件缺少字段: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"错误: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
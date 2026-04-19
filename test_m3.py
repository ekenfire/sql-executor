"""
测试 M3: sql_generator.py
测试四个场景：单表查询、跨表查询、多表查询、其他场景
"""
import asyncio
import json
import sys
import io

# 修复Windows控制台编码问题
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# 使用真实的LLM客户端
from llm_client import QwenClient, DeepSeekClient
from sql_generator import SQLGenerator


async def test_single_table():
    """场景1：单表查询"""
    print("=" * 60)
    print("场景1：单表查询")
    print("=" * 60)

    question = "查询所有用户的信息"

    try:
        selected_tables = await generator.select_tables(question)
        print(f"选择的表: {[t['name'] for t in selected_tables]}")

        sql = await generator.generate_sql(question, selected_tables)
        print(f"生成的SQL: {sql}")
        print("✅ 单表查询测试通过\n")
        return True
    except Exception as e:
        print(f"❌ 单表查询测试失败: {e}\n")
        return False


async def test_cross_table():
    """场景2：跨表查询（需要JOIN）"""
    print("=" * 60)
    print("场景2：跨表查询")
    print("=" * 60)

    question = "查询每个订单对应的用户姓名和电话号码"

    try:
        selected_tables = await generator.select_tables(question)
        print(f"选择的表: {[t['name'] for t in selected_tables]}")

        sql = await generator.generate_sql(question, selected_tables)
        print(f"生成的SQL: {sql}")
        print("✅ 跨表查询测试通过\n")
        return True
    except Exception as e:
        print(f"❌ 跨表查询测试失败: {e}\n")
        return False


async def test_multi_table():
    """场景3：多表查询（聚合统计）"""
    print("=" * 60)
    print("场景3：多表查询（聚合统计）")
    print("=" * 60)

    question = "统计每个商品分类下的商品数量"

    try:
        selected_tables = await generator.select_tables(question)
        print(f"选择的表: {[t['name'] for t in selected_tables]}")

        sql = await generator.generate_sql(question, selected_tables)
        print(f"生成的SQL: {sql}")
        print("✅ 多表查询测试通过\n")
        return True
    except Exception as e:
        print(f"❌ 多表查询测试失败: {e}\n")
        return False


async def test_other():
    """场景4：其他场景"""
    print("=" * 60)
    print("场景4：其他场景（子查询、排序、分页）")
    print("=" * 60)

    questions = [
        "查询订单金额最高的10个订单",
        "查询最近7天没有购买记录的用户",
        "分页查询第2页的用户数据，每页20条"
    ]

    all_passed = True
    for i, question in enumerate(questions, 1):
        print(f"  子场景 {i}: {question}")
        try:
            selected_tables = await generator.select_tables(question)
            sql = await generator.generate_sql(question, selected_tables)
            print(f"    生成的SQL: {sql}")
            print(f"    选择的表: {[t['name'] for t in selected_tables]}")
            print(f"    ✅ 通过")
        except Exception as e:
            print(f"    ❌ 失败: {e}")
            all_passed = False

    if all_passed:
        print("✅ 其他场景测试通过\n")
    else:
        print("❌ 其他场景测试失败\n")

    return all_passed


async def main():
    global generator

    # 加载配置
    with open("config.json", "r", encoding="utf-8") as f:
        config = json.load(f)

    # 优先使用命令行参数，其次使用环境变量，最后使用配置文件
    # 优先使用命令行参数，其次使用环境变量，最后使用配置文件
    import os
    api_key = (sys.argv[1] if len(sys.argv) > 1 else None) or os.environ.get("QWEN_API_KEY") or config.get("llm", {}).get("api_key", "")
    if not api_key or api_key == "sk-xxxxxxxx":
        print("[X] 请设置环境变量 QWEN_API_KEY 或在config.json中配置有效的API key")
        print("    设置方法: set QWEN_API_KEY=你的key")
        sys.exit(1)

    # 创建LLM客户端和SQL生成器（根据API key格式自动选择）
    if "deepseek" in api_key.lower() or len(api_key) > 30:
        # 看起来是DeepSeek格式的key
        llm_client = DeepSeekClient(
            api_key=api_key,
            model="deepseek-chat",
            timeout=config.get("llm", {}).get("timeout", 60)
        )
        print(f"使用 DeepSeek 客户端")
    else:
        llm_client = QwenClient(
            api_key=api_key,
            model=config.get("llm", {}).get("model", "qwen-plus"),
            timeout=config.get("llm", {}).get("timeout", 60)
        )
        print(f"使用 Qwen 客户端")

    generator = SQLGenerator(llm_client)

    print("\n" + "=" * 60)
    print("开始测试 M3: sql_generator.py")
    print("=" * 60 + "\n")

    # 运行测试
    results = {
        "单表查询": await test_single_table(),
        "跨表查询": await test_cross_table(),
        "多表查询": await test_multi_table(),
        "其他场景": await test_other()
    }

    # 汇总结果
    print("=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    for name, passed in results.items():
        status = "✅ 通过" if passed else "❌ 失败"
        print(f"  {name}: {status}")

    total = len(results)
    passed = sum(1 for v in results.values() if v)
    print(f"\n总计: {passed}/{total} 通过")

    return passed == total


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)
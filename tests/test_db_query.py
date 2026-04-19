# -*- coding: utf-8 -*-
import sys
import io
from pathlib import Path

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.path.insert(0, str(Path(__file__).parent.parent))

from tests.sqlite_client import SQLiteClient


def test_connection():
    print("\n[Test 1] Database connection and disconnect")
    db = SQLiteClient("tests/test.db")
    db.connect()
    assert db.connection is not None
    db.disconnect()
    assert db.connection is None
    print("[OK] Passed")


def test_context_manager():
    print("\n[Test 2] Context manager")
    with SQLiteClient("tests/test.db") as db:
        assert db.connection is not None
    print("[OK] Passed")


def test_basic_query():
    print("\n[Test 3] Basic query")
    with SQLiteClient("tests/test.db") as db:
        results = db.execute_query("SELECT * FROM users")
        assert len(results) == 4
        assert results[0]["name"] == "张三"
    print("[OK] Passed")


def test_parameterized_query():
    print("\n[Test 4] Parameterized query")
    with SQLiteClient("tests/test.db") as db:
        results = db.execute_query("SELECT * FROM users WHERE age > ?", (28,))
        assert len(results) == 2
        for row in results:
            assert row["age"] > 28
    print("[OK] Passed")


def test_row_limit():
    print("\n[Test 5] Row limit")
    with SQLiteClient("tests/test.db", max_rows=2) as db:
        results = db.execute_query("SELECT * FROM users")
        assert len(results) <= 2
    print("[OK] Passed")


def test_join_query():
    print("\n[Test 6] Join query")
    with SQLiteClient("tests/test.db") as db:
        results = db.execute_query("""
            SELECT u.name as user_name, p.name as product_name, o.quantity
            FROM orders o
            JOIN users u ON o.user_id = u.id
            JOIN products p ON o.product_id = p.id
        """)
        assert len(results) == 5
        assert results[0]["user_name"] == "张三"
    print("[OK] Passed")


def test_get_schema():
    print("\n[Test 7] Get schema")
    with SQLiteClient("tests/test.db") as db:
        schema = db.get_schema()

        assert "users" in schema["tables"]
        assert "orders" in schema["tables"]
        assert "products" in schema["tables"]

        user_columns = schema["tables"]["users"]["columns"]
        assert any(col["name"] == "name" for col in user_columns)
        assert any(col["name"] == "email" for col in user_columns)

    print("[OK] Passed")


def test_aggregate_query():
    print("\n[Test 8] Aggregate query")
    with SQLiteClient("tests/test.db") as db:
        results = db.execute_query("""
            SELECT COUNT(*) as total, SUM(total_price) as total_amount
            FROM orders
        """)
        assert len(results) == 1
        assert results[0]["total"] == 5
    print("[OK] Passed")


def main():
    print("=" * 50)
    print("Testing db_query.py (SQLite version)")
    print("=" * 50)

    try:
        test_connection()
        test_context_manager()
        test_basic_query()
        test_parameterized_query()
        test_row_limit()
        test_join_query()
        test_get_schema()
        test_aggregate_query()

        print("\n" + "=" * 50)
        print("All tests passed!")
        print("=" * 50)
    except AssertionError as e:
        print(f"\n[FAIL] Test failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n[ERROR] Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()

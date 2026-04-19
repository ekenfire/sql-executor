"""
初始化测试数据库（电商场景）
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "test.db"

# 电商核心表（测试用）
TABLES = [
    """
    CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username VARCHAR(50) NOT NULL,
        email VARCHAR(100),
        phone VARCHAR(20),
        nickname VARCHAR(50),
        status TINYINT DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS user_addresses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        receiver_name VARCHAR(50) NOT NULL,
        phone VARCHAR(20) NOT NULL,
        province VARCHAR(50),
        city VARCHAR(50),
        district VARCHAR(50),
        detail_address VARCHAR(200),
        is_default TINYINT DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS shops (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shop_name VARCHAR(100) NOT NULL,
        owner_id INTEGER,
        category VARCHAR(50),
        status TINYINT DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS categories (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        parent_id INTEGER DEFAULT 0,
        name VARCHAR(50) NOT NULL,
        level TINYINT DEFAULT 1,
        sort_order INT DEFAULT 0,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        shop_id INTEGER NOT NULL,
        category_id INTEGER,
        product_name VARCHAR(200) NOT NULL,
        product_code VARCHAR(50),
        price DECIMAL(10,2) NOT NULL,
        cost DECIMAL(10,2),
        stock INTEGER DEFAULT 0,
        sold_count INTEGER DEFAULT 0,
        status TINYINT DEFAULT 1,
        description TEXT,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS product_skus (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        sku_code VARCHAR(50),
        spec_name VARCHAR(100),
        price DECIMAL(10,2) NOT NULL,
        stock INTEGER DEFAULT 0,
        status TINYINT DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS inventory (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        product_id INTEGER NOT NULL,
        warehouse_id INTEGER,
        quantity INTEGER DEFAULT 0,
        available_quantity INTEGER DEFAULT 0,
        locked_quantity INTEGER DEFAULT 0,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS warehouses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        warehouse_name VARCHAR(100) NOT NULL,
        province VARCHAR(50),
        city VARCHAR(50),
        address VARCHAR(200),
        status TINYINT DEFAULT 1
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS carts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        sku_id INTEGER,
        quantity INT DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_no VARCHAR(50) NOT NULL UNIQUE,
        user_id INTEGER NOT NULL,
        shop_id INTEGER NOT NULL,
        total_amount DECIMAL(10,2) NOT NULL,
        pay_amount DECIMAL(10,2) NOT NULL,
        freight DECIMAL(10,2) DEFAULT 0,
        status TINYINT DEFAULT 1,
        pay_time DATETIME,
        ship_time DATETIME,
        receive_time DATETIME,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
        updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS order_items (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        sku_id INTEGER,
        product_name VARCHAR(200),
        sku_spec VARCHAR(100),
        price DECIMAL(10,2) NOT NULL,
        quantity INT NOT NULL,
        total_amount DECIMAL(10,2) NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS payments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        pay_no VARCHAR(100) NOT NULL,
        payment_method VARCHAR(20),
        amount DECIMAL(10,2) NOT NULL,
        status TINYINT DEFAULT 1,
        pay_time DATETIME,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS shipments (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        express_company VARCHAR(50),
        express_no VARCHAR(50),
        status TINYINT DEFAULT 1,
        ship_time DATETIME,
        deliver_time DATETIME,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        user_id INTEGER NOT NULL,
        rating TINYINT DEFAULT 5,
        content TEXT,
        images VARCHAR(500),
        status TINYINT DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS refunds (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        order_item_id INTEGER,
        refund_no VARCHAR(50) NOT NULL,
        refund_type TINYINT,
        amount DECIMAL(10,2) NOT NULL,
        reason VARCHAR(200),
        status TINYINT DEFAULT 1,
        handle_time DATETIME,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS coupons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        coupon_name VARCHAR(100) NOT NULL,
        coupon_type TINYINT DEFAULT 1,
        discount DECIMAL(10,2),
        min_amount DECIMAL(10,2),
        total_count INT,
        remain_count INT,
        start_time DATETIME,
        end_time DATETIME,
        status TINYINT DEFAULT 1,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS user_coupons (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        coupon_id INTEGER NOT NULL,
        status TINYINT DEFAULT 1,
        used_time DATETIME,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS favorites (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS sms_records (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        phone VARCHAR(20) NOT NULL,
        template_code VARCHAR(50),
        content VARCHAR(500),
        status TINYINT DEFAULT 1,
        send_time DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS operation_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        module VARCHAR(50),
        action VARCHAR(50),
        ip_address VARCHAR(50),
        description VARCHAR(500),
        created_at DATETIME DEFAULT CURRENT_TIMESTAMP
    )
    """
]


def init_db():
    # 删除旧数据库
    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 创建表
    for sql in TABLES:
        cursor.executescript(sql)

    # 插入测试数据
    # 用户
    cursor.executemany(
        "INSERT INTO users (username, email, phone, nickname) VALUES (?, ?, ?, ?)",
        [
            ("zhangsan", "zhangsan@example.com", "13800138000", "张三"),
            ("lisi", "lisi@example.com", "13800138001", "李四"),
            ("wangwu", "wangwu@example.com", "13800138002", "王五"),
        ]
    )

    # 商家
    cursor.executemany(
        "INSERT INTO shops (shop_name, owner_id, category) VALUES (?, ?, ?)",
        [
            ("数码旗舰店", 1, "电子产品"),
            ("服装专营店", 2, "服装"),
            ("食品超市", 3, "食品"),
        ]
    )

    # 商品分类
    cursor.executemany(
        "INSERT INTO categories (parent_id, name, level) VALUES (?, ?, ?)",
        [
            (0, "电子产品", 1),
            (0, "服装", 1),
            (0, "食品", 1),
            (1, "手机", 2),
            (1, "电脑", 2),
            (2, "男装", 2),
            (2, "女装", 2),
        ]
    )

    # 商品
    cursor.executemany(
        "INSERT INTO products (shop_id, category_id, product_name, product_code, price, cost, stock, sold_count) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            (1, 4, "iPhone 15 Pro", "IP15P-256", 8999.00, 7000.00, 100, 50),
            (1, 5, "MacBook Pro 14寸", "MBP14-M3", 15999.00, 12000.00, 30, 10),
            (2, 6, "男士T恤", "MTEE-BLK-L", 99.00, 40.00, 500, 200),
            (2, 7, "女士连衣裙", "WDRS-PNK-M", 299.00, 120.00, 200, 80),
            (3, 8, "有机大米5kg", "RICE-5KG", 59.00, 30.00, 1000, 500),
        ]
    )

    # 仓库
    cursor.executemany(
        "INSERT INTO warehouses (warehouse_name, province, city, address) VALUES (?, ?, ?, ?)",
        [
            ("北京仓", "北京", "北京", "北京市朝阳区"),
            ("上海仓", "上海", "上海", "上海市浦东新区"),
            ("广州仓", "广东", "广州", "广州市白云区"),
        ]
    )

    # 库存
    cursor.executemany(
        "INSERT INTO inventory (product_id, warehouse_id, quantity, available_quantity) VALUES (?, ?, ?, ?)",
        [
            (1, 1, 50, 50),
            (1, 2, 30, 30),
            (1, 3, 20, 20),
            (2, 1, 20, 20),
            (2, 2, 10, 10),
            (3, 3, 500, 500),
            (4, 3, 200, 200),
            (5, 2, 1000, 1000),
        ]
    )

    # 订单
    cursor.executemany(
        "INSERT INTO orders (order_no, user_id, shop_id, total_amount, pay_amount, freight, status) VALUES (?, ?, ?, ?, ?, ?, ?)",
        [
            ("ORDER20240401001", 1, 1, 8999.00, 8999.00, 0, 4),
            ("ORDER20240401002", 2, 2, 398.00, 398.00, 10, 3),
            ("ORDER20240401003", 3, 3, 59.00, 59.00, 5, 2),
        ]
    )

    conn.commit()
    conn.close()
    print(f"测试数据库已创建: {DB_PATH}")
    print(f"共创建 {len(TABLES)} 张表")


if __name__ == "__main__":
    init_db()
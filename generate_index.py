"""
生成 table_index.json 元数据索引
"""
import sqlite3
import json

# 表描述
TABLE_DESCS = {
    'users': '用户表',
    'user_addresses': '用户地址表',
    'shops': '商家店铺表',
    'categories': '商品分类表',
    'products': '商品表',
    'product_skus': '商品SKU规格表',
    'inventory': '库存表',
    'warehouses': '仓库表',
    'carts': '购物车表',
    'orders': '订单表',
    'order_items': '订单明细表',
    'payments': '支付记录表',
    'shipments': '物流表',
    'reviews': '商品评价表',
    'refunds': '退换货表',
    'coupons': '优惠券表',
    'user_coupons': '用户优惠券表',
    'favorites': '商品收藏表',
    'sms_records': '短信发送记录表',
    'operation_logs': '操作日志表'
}

# 字段描述
FIELD_DESCS = {
    'users': {
        'id': '用户ID', 'username': '用户名', 'email': '邮箱', 'phone': '手机号',
        'nickname': '昵称', 'status': '状态:1正常,0禁用', 'created_at': '注册时间', 'updated_at': '更新时间'
    },
    'user_addresses': {
        'id': '地址ID', 'user_id': '用户ID', 'receiver_name': '收货人姓名', 'phone': '收货人电话',
        'province': '省份', 'city': '城市', 'district': '区县', 'detail_address': '详细地址',
        'is_default': '是否默认地址', 'created_at': '创建时间'
    },
    'shops': {
        'id': '店铺ID', 'shop_name': '店铺名称', 'owner_id': '店主用户ID', 'category': '店铺类目',
        'status': '状态:1营业,0关闭', 'created_at': '创建时间'
    },
    'categories': {
        'id': '分类ID', 'parent_id': '父分类ID', 'name': '分类名称', 'level': '层级',
        'sort_order': '排序', 'created_at': '创建时间'
    },
    'products': {
        'id': '商品ID', 'shop_id': '店铺ID', 'category_id': '分类ID', 'product_name': '商品名称',
        'product_code': '商品编码', 'price': '售价', 'cost': '成本价', 'stock': '库存数量',
        'sold_count': '销量', 'status': '状态:1上架,0下架', 'description': '商品描述',
        'created_at': '创建时间', 'updated_at': '更新时间'
    },
    'product_skus': {
        'id': 'SKU ID', 'product_id': '商品ID', 'sku_code': 'SKU编码', 'spec_name': '规格名称',
        'price': '售价', 'stock': '库存', 'status': '状态'
    },
    'inventory': {
        'id': '库存ID', 'product_id': '商品ID', 'warehouse_id': '仓库ID', 'quantity': '库存数量',
        'available_quantity': '可用数量', 'locked_quantity': '锁定数量', 'updated_at': '更新时间'
    },
    'warehouses': {
        'id': '仓库ID', 'warehouse_name': '仓库名称', 'province': '省份', 'city': '城市',
        'address': '详细地址', 'status': '状态'
    },
    'carts': {
        'id': '购物车ID', 'user_id': '用户ID', 'product_id': '商品ID', 'sku_id': 'SKU ID',
        'quantity': '数量', 'created_at': '创建时间'
    },
    'orders': {
        'id': '订单ID', 'order_no': '订单号', 'user_id': '用户ID', 'shop_id': '店铺ID',
        'total_amount': '订单总金额', 'pay_amount': '实付金额', 'freight': '运费',
        'status': '状态:1待付款,2已付款,3已发货,4已完成,5已取消',
        'pay_time': '支付时间', 'ship_time': '发货时间', 'receive_time': '收货时间',
        'created_at': '创建时间', 'updated_at': '更新时间'
    },
    'order_items': {
        'id': '明细ID', 'order_id': '订单ID', 'product_id': '商品ID', 'sku_id': 'SKU ID',
        'product_name': '商品名称', 'sku_spec': '规格', 'price': '单价', 'quantity': '数量',
        'total_amount': '小计', 'created_at': '创建时间'
    },
    'payments': {
        'id': '支付ID', 'order_id': '订单ID', 'pay_no': '支付流水号',
        'payment_method': '支付方式:alipay,wechat,card', 'amount': '支付金额',
        'status': '状态:1成功,0失败', 'pay_time': '支付时间', 'created_at': '创建时间'
    },
    'shipments': {
        'id': '物流ID', 'order_id': '订单ID', 'express_company': '快递公司', 'express_no': '快递单号',
        'status': '状态:1已发货,2运输中,3已签收', 'ship_time': '发货时间',
        'deliver_time': '签收时间', 'created_at': '创建时间'
    },
    'reviews': {
        'id': '评价ID', 'order_id': '订单ID', 'product_id': '商品ID', 'user_id': '用户ID',
        'rating': '评分1-5', 'content': '评价内容', 'images': '评价图片,逗号分隔',
        'status': '状态:1显示,0隐藏', 'created_at': '创建时间'
    },
    'refunds': {
        'id': '退款ID', 'order_id': '订单ID', 'order_item_id': '订单明细ID', 'refund_no': '退款单号',
        'refund_type': '类型:1仅退款,2退货退款', 'amount': '退款金额', 'reason': '退款原因',
        'status': '状态:1待处理,2已退款,3已拒绝', 'handle_time': '处理时间', 'created_at': '创建时间'
    },
    'coupons': {
        'id': '优惠券ID', 'coupon_name': '优惠券名称', 'coupon_type': '类型:1满减,2折扣',
        'discount': '优惠金额或折扣', 'min_amount': '最低消费', 'total_count': '发放总量',
        'remain_count': '剩余数量', 'start_time': '开始时间', 'end_time': '结束时间',
        'status': '状态', 'created_at': '创建时间'
    },
    'user_coupons': {
        'id': '用户优惠券ID', 'user_id': '用户ID', 'coupon_id': '优惠券ID',
        'status': '状态:1未使用,0已使用', 'used_time': '使用时间', 'created_at': '创建时间'
    },
    'favorites': {
        'id': '收藏ID', 'user_id': '用户ID', 'product_id': '商品ID', 'created_at': '创建时间'
    },
    'sms_records': {
        'id': '短信ID', 'phone': '手机号', 'template_code': '模板编码', 'content': '短信内容',
        'status': '状态:1成功,0失败', 'send_time': '发送时间'
    },
    'operation_logs': {
        'id': '日志ID', 'user_id': '操作用户ID', 'module': '模块', 'action': '操作',
        'ip_address': 'IP地址', 'description': '描述', 'created_at': '创建时间'
    }
}


def generate_index(db_path: str, output_path: str):
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    tables = cursor.fetchall()

    table_index = {'tables': []}

    for (table_name,) in tables:
        cursor.execute(f'PRAGMA table_info({table_name})')
        columns = cursor.fetchall()

        table_info = {
            'name': table_name,
            'description': TABLE_DESCS.get(table_name, table_name),
            'fields': []
        }

        for col in columns:
            col_id, name, col_type, notnull, default, pk = col
            field_desc = FIELD_DESCS.get(table_name, {}).get(name, name)
            table_info['fields'].append({
                'name': name,
                'type': col_type,
                'description': field_desc
            })

        table_index['tables'].append(table_info)

    conn.close()

    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(table_index, f, ensure_ascii=False, indent=2)

    print(f'生成 table_index.json，共 {len(table_index["tables"])} 张表')


if __name__ == '__main__':
    generate_index('tests/test.db', 'table_index.json')
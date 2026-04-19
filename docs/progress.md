# 项目进度

---

## 阶段 MVP（ClaudeCode）

目标：自然语言 → 可执行的 MySQL 查询 → Excel 导出

### 任务清单

| ID | 任务 | 说明 | 状态 |
|----|------|------|------|
| M1 | config.json | 配置文件：数据库连接、LLM配置、输出路径 | ✅ 已完成 |
| M2 | table_index.json | 元数据索引：读取DDL生成表/字段语义描述 | ✅ 已完成 |
| M3 | sql_generator.py | 两阶段SQL生成器：语义选表+生成SQL | ✅ 已完成 |
| M4 | executor.py | 纠错执行引擎：执行→报错→LLM修正→重试 | ✅ 已完成 |
| M5 | exporter.py | Excel导出：pandas → .xlsx | ✅ 已完成 |

### 进度

已完成：5/5 (100%)

---

## 阶段 M1：配置文件

**文件**: `config.json`

**内容**:
```json
{
  "database": {
    "host": "localhost",
    "port": 3306,
    "user": "readonly_user",
    "password": "xxx",
    "database": "my_db"
  },
  "llm": {
    "provider": "qwen|deepseek|glm",
    "api_key": "xxx",
    "model": "xxx"
  },
  "output": {
    "path": "./output",
    "filename_template": "{date}_{query}.xlsx"
  },
  "executor": {
    "max_retries": 3
  }
}
```

---

## 阶段 M2：元数据索引

**文件**: `table_index.json`

**生成方式**: 读取数据库 DDL 或手动编写表/字段的中文描述

**结构**:
```json
{
  "tables": [
    {
      "name": "orders",
      "description": "订单表",
      "fields": [
        {"name": "id", "description": "订单ID"},
        {"name": "user_id", "description": "用户ID"},
        {"name": "amount", "description": "订单金额"},
        {"name": "created_at", "description": "创建时间"}
      ]
    }
  ]
}
```

---

## 阶段 M3：两阶段SQL生成器

**文件**: `sql_generator.py`

### 阶段1：语义选表
- 读取 `table_index.json`
- 根据用户问题，语义匹配选择最相关的候选表（10-20张）
- 输出候选表列表

### 阶段2：生成SQL
- 读取候选表的 DDL
- 结合 prompt 调用 LLM 生成 MySQL 查询语句
- 输出 SQL 语句

**Prompt 示例**:
```
你是 MySQL 专家。根据以下表结构和用户问题，生成 SQL 查询。

表结构:
{ddl}

用户问题: {question}

请生成 SQL，只返回 SQL 语句，不要其他内容。
```

---

## 阶段 M4：纠错执行引擎

**文件**: `executor.py`

**流程**:
1. 执行 SQL
2. 若执行成功，返回结果
3. 若报错，捕获错误信息（错误码、错误消息）
4. 将错误信息回传给 LLM 进行修正
5. 重新尝试执行
6. 重复步骤1-5，直到成功或达到最大重试次数

**配置**:
- `max_retries`: 最大重试次数（默认3次）

**错误处理**:
- 语法错误：修正 SQL 语法
- 字段不存在：检查字段名是否正确
- 表不存在：检查表名是否正确
- 权限错误：提示权限不足

---

## 阶段 M5：Excel导出

**文件**: `executor.py`

**功能**:
- 使用 pandas 将查询结果转为 DataFrame
- 导出为 .xlsx 格式
- 保存到配置指定的输出路径

**配置**:
- `output.path`: 输出目录（默认 ./output）
- `output.filename_template`: 文件名模板，支持变量 `{date}`, `{query}`

**示例**:
```python
filename = f"{date}_{sanitized_query}.xlsx"
output_path = os.path.join(config["output"]["path"], filename)
df.to_excel(output_path, index=False)
```

---

## 后续：迁移到 DeerFlow

待规划...

---

## 总体进度

- MVP: 5/5 (100%)
- DeerFlow: 待规划